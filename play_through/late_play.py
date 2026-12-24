from datetime import datetime, timedelta
from typing import Any

from play_through.arcade_browser import ArcadeBrowser
from play_through.device_made_id import DeviceMadeId
from play_through.play_through import PlayThrough
from play_through.story import Story


class LatePlay(Story):
    DAYS_LATE = 3
    BOTH_ANSWERS = {
        "skill": "made-up.skill",
        "answers": 2,
        "percentCorrect": 50,
        "medianMs": 3000,
        "missed": [{"question": "7 × 8", "times": 1, "mostPicked": "54"}],
    }
    THE_LATE_ANSWER = {
        "skill": "made-up.skill",
        "answers": 1,
        "percentCorrect": 100,
        "medianMs": 3000,
        "missed": [],
    }

    def __init__(self, browser: ArcadeBrowser, played: PlayThrough) -> None:
        self.browser = browser
        self.played = played
        self.device_id = DeviceMadeId.new("dev")
        self.session_id = DeviceMadeId.new("ses")
        self.run_id = DeviceMadeId.new("run")
        self.started = played.run_started - timedelta(days=self.DAYS_LATE)
        self.finished = self.started + timedelta(seconds=90)
        self.day_played = played.their_day - timedelta(days=self.DAYS_LATE)
        self.player = f"/api/v1/players/{played.player['id']}"
        self.events = f"/api/v1/runs/{self.run_id}/events"

    def run(self) -> None:
        self.join_on_another_computer()
        self.send_a_run_from_days_ago()
        self.send_its_finish_before_its_middle()
        self.fill_the_gap()
        self.find_it_on_the_day_it_was_played()
        self.lead_the_board_with_it()
        self.send_an_old_save()

    def join_on_another_computer(self) -> None:
        joined = self.browser.call("PUT", f"/api/v1/devices/{self.device_id}")
        self.expect(joined, 204, "joining on another computer")
        players = self.browser.call("GET", "/api/v1/players")
        self.expect(players, 200, "listing players on the other computer")
        devices = self.browser.call("GET", "/api/v1/devices")
        self.expect(devices, 200, "listing devices on the other computer")
        ids = {device["id"] for device in devices.body["devices"]}
        self.check(
            self.played.player in players.body["players"]
            and {self.device_id, self.played.device_id} <= ids,
            f"the other computer doesn't see the same group: {devices.body}",
        )
        self.done("joined on another computer and found the same player and devices")

    def send_a_run_from_days_ago(self) -> None:
        session = {
            "device": self.device_id,
            "player": self.played.player["id"],
            "startedAt": self.as_javascript_writes(self.started),
        }
        run = {
            "session": self.session_id,
            "room": None,
            "game": self.played.game,
            "version": "v0.0.1",
            "startedAt": self.as_javascript_writes(self.started),
        }
        sent = self.browser.call("PUT", f"/api/v1/sessions/{self.session_id}", session)
        self.expect(sent, 204, "sending a session from days ago")
        sent = self.browser.call("PUT", f"/api/v1/runs/{self.run_id}", run)
        self.expect(sent, 204, "sending a run from days ago")
        first_two = [
            self.event(1, "level", self.after(5), level="maze", outcome="started"),
            self.answer(2, picked="56", ms=3000, at=self.after(20)),
        ]
        taken = self.browser.call("POST", self.events, {"events": first_two})
        self.expect(taken, 200, "sending its first events days late")
        self.check_the_report(
            self.how_both_runs_went(abandoned=1),
            self.BOTH_ANSWERS,
            "a run from days ago with no finish isn't abandoned",
        )
        self.done(
            f"sent a run played {self.DAYS_LATE} days ago with no finish, and the "
            "report calls it abandoned"
        )

    def send_its_finish_before_its_middle(self) -> None:
        finish = self.event(
            4,
            "finish",
            self.finished,
            outcome="won",
            score=1500,
            stats={"goblins": 20},
        )
        taken = self.browser.call("POST", self.events, {"events": [finish]})
        self.expect(taken, 200, "sending the finish before the event before it")
        self.check_the_report(
            self.how_both_runs_went(incomplete=1),
            self.BOTH_ANSWERS,
            "a finish with an event missing before it counted as a win",
        )
        self.done("its finish arrived with an event missing, so it is incomplete")

    def fill_the_gap(self) -> None:
        missing = self.event(3, "level", self.after(60), level="maze", outcome="passed")
        taken = self.browser.call("POST", self.events, {"events": [missing]})
        self.expect(taken, 200, "sending the missing event last")
        self.check_the_report(
            self.how_both_runs_went(won=2, bestScore=1500),
            self.BOTH_ANSWERS,
            "the late run isn't a second win with the best score",
        )
        self.done("the missing event arrived last, and now it is a win with 1500")

    def find_it_on_the_day_it_was_played(self) -> None:
        then, today = self.day_played, self.played.their_day
        self.check_the_report(
            self.how_one_run_went(bestScore=1500),
            self.THE_LATE_ANSWER,
            f"the late run isn't the only one on {then}",
            f"?from={then}&to={then}",
        )
        self.check_the_report(
            self.how_one_run_went(bestScore=1200),
            self.played.THE_SKILL_PRACTISED,
            f"the late run was counted on {today}, the day it arrived",
            f"?from={today}&to={today}",
        )
        self.done(f"it counts on {then}, the day it was played, not the day it arrived")

    def lead_the_board_with_it(self) -> None:
        board = f"/api/v1/games/{self.played.game}/leaders"
        then, today = self.day_played, self.played.their_day
        expected = {
            "": 1500,
            "?by=wins": 2,
            "?by=stats.goblins": 20,
            f"?from={then}&to={then}": 1500,
            f"?from={today}&to={today}": 1200,
        }
        for query, value in expected.items():
            leaders = self.browser.call("GET", f"{board}{query}")
            self.expect(leaders, 200, f"the leaderboard{query}")
            self.check(
                [leader["value"] for leader in leaders.body["leaders"]] == [value],
                f"the board{query} isn't one player on {value}: {leaders.body}",
            )
        best = self.browser.call("GET", board).body["leaders"][0]
        set_at = self.finished.strftime("%Y-%m-%dT%H:%M:%SZ")
        self.check(
            best["at"] == set_at and best["player"] == self.played.player,
            f"the best score isn't as of {set_at}, when that run finished: {best}",
        )
        self.done(
            "the late run leads the board with 1500, as of the moment it finished "
            f"{self.DAYS_LATE} days ago"
        )

    def send_an_old_save(self) -> None:
        saves = f"{self.player}/games/{self.played.game}/saves"
        from_then = {
            "session": self.session_id,
            "savedAt": self.as_javascript_writes(self.after(120)),
            "data": {"chapter": "cellar"},
        }
        loaded = self.browser.call("GET", f"{saves}/current")
        self.expect(loaded, 200, "loading on the other computer")
        kept = self.browser.call("PUT", f"{saves}/{DeviceMadeId.new('sav')}", from_then)
        self.expect(kept, 200, "sending a save from days ago")
        newest = self.played.newest_save_id
        self.check(
            loaded.body["id"] == newest and kept.body["id"] == newest,
            f"a save from days ago replaced the newer one: {kept.body}",
        )
        self.done(
            "loaded the first computer's save here, and an old save sent from "
            "here didn't replace it"
        )

    def check_the_report(
        self,
        game: dict[str, Any],
        skill: dict[str, Any],
        complaint: str,
        query: str = "",
    ) -> None:
        report = self.browser.call("GET", f"{self.player}/report{query}")
        self.expect(report, 200, f"the report{query}")
        games = [self.without_seconds(each) for each in report.body["games"]]
        self.check(
            games == [game] and report.body["skills"] == [skill],
            f"{complaint}: {report.body}",
        )

    def how_both_runs_went(self, **changes: int) -> dict[str, Any]:
        return {**self.how_one_run_went(), "runs": 2, **changes}

    def how_one_run_went(self, **changes: int) -> dict[str, Any]:
        return {
            "game": self.played.game,
            **self.played.HOW_THE_GAME_WENT,
            **changes,
        }

    def after(self, seconds: int) -> datetime:
        return self.started + timedelta(seconds=seconds)
