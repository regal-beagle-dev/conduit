import re
import secrets
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from play_through.arcade_browser import ArcadeBrowser
from play_through.arcade_response import ArcadeResponse
from play_through.device_made_id import DeviceMadeId
from play_through.step_failed import StepFailed


class PlayThrough:
    ID = re.compile(r"[a-z]{3}_[0-9A-Za-z]{24}")
    TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
    ANOTHER_SITE = "https://not-the-arcade.example"
    A_DAY_AHEAD = ("Pacific/Kiritimati", timezone(timedelta(hours=14)))
    A_DAY_BEHIND = ("Pacific/Pago_Pago", timezone(timedelta(hours=-11)))
    NOTHING_PLAYED = {"runs": 0, "seconds": 0, "games": [], "skills": []}
    HOW_THE_GAME_WENT = {
        "runs": 1,
        "won": 1,
        "lost": 0,
        "tied": 0,
        "completed": 0,
        "incomplete": 0,
        "abandoned": 0,
        "bestScore": 1200,
    }
    THE_SKILL_PRACTISED = {
        "skill": "made-up.skill",
        "answers": 1,
        "percentCorrect": 0,
        "medianMs": None,
        "missed": [{"question": "7 × 8", "times": 1, "mostPicked": "54"}],
    }

    def __init__(self, browser: ArcadeBrowser) -> None:
        self.browser = browser
        self.device_id = DeviceMadeId.new("dev")
        self.session_id = DeviceMadeId.new("ses")
        self.run_id = DeviceMadeId.new("run")
        self.run_started = datetime.now(UTC)
        self.game = f"made-up-{secrets.token_hex(3)}"
        self.their_day = self.run_started.date()
        self.nickname = f"Comet {secrets.token_hex(3)}"
        self.player: dict[str, Any] = {}

    def run(self) -> None:
        self.read_the_description()
        self.join_the_arcade()
        self.find_nobody_playing_yet()
        self.add_a_player()
        self.name_this_device()
        self.pick_the_player()
        self.send_the_session()
        self.send_a_run()
        self.send_events_out_of_order()
        self.save_and_load()
        self.read_the_report()
        self.read_the_leaderboard()
        self.be_refused_from_another_site()
        self.stop_playing()

    def read_the_description(self) -> None:
        described = self.browser.call("GET", "/api/v1/openapi.json")
        self.expect(described, 200, "the API's description")
        self.check(
            "/api/v1/profile" in described.body["paths"],
            "the description doesn't list the profile route",
        )
        self.done(f"read the API's description: {len(described.body['paths'])} paths")

    def join_the_arcade(self) -> None:
        joined = self.browser.call("PUT", f"/api/v1/devices/{self.device_id}")
        self.expect(joined, 204, "joining")
        cookie = joined.cookie
        if cookie is None:
            raise StepFailed("joining didn't hand back a cookie")
        self.check(
            bool(cookie["httponly"])
            and bool(cookie["secure"])
            and cookie["samesite"] == "Strict",
            f"the cookie isn't HttpOnly, Secure and SameSite=Strict: {cookie.output()}",
        )
        self.done("joined the arcade and was handed a cookie the contract's way")

    def find_nobody_playing_yet(self) -> None:
        profile = self.browser.call("GET", "/api/v1/profile")
        self.expect(profile, 401, "the profile before anyone is picked")
        self.check("error" in profile.body, f"a 401 with no sentence: {profile.body}")
        self.done(f"nobody is playing yet: {profile.body['error']}")

    def add_a_player(self) -> None:
        added = self.browser.call(
            "POST", "/api/v1/players", {"nickname": self.nickname, "avatar": {}}
        )
        self.expect(added, 201, "adding a player")
        self.player = added.body
        self.check(
            self.ID.fullmatch(self.player["id"]) is not None
            and self.player["id"].startswith("plr_")
            and self.player["nickname"] == self.nickname
            and self.player["avatar"] == {},
            f"the new player isn't in the contract's shape: {self.player}",
        )
        listed = self.browser.call("GET", "/api/v1/players")
        self.expect(listed, 200, "listing players")
        self.check(
            self.player in listed.body["players"],
            f"the new player isn't in the list: {listed.body}",
        )
        self.done(f"added {self.nickname} and found them in the list of players")

    def name_this_device(self) -> None:
        named = self.browser.call(
            "PATCH", f"/api/v1/devices/{self.device_id}", {"name": "play-through"}
        )
        self.expect(named, 200, "naming the device")
        listed = self.browser.call("GET", "/api/v1/devices")
        self.expect(listed, 200, "listing devices")
        mine = [each for each in listed.body["devices"] if each["id"] == self.device_id]
        self.check(
            len(mine) == 1
            and mine[0]["name"] == "play-through"
            and self.TIME.fullmatch(mine[0]["lastSeenAt"]) is not None,
            f"this device isn't listed the contract's way: {listed.body}",
        )
        self.done(
            f"named this device and found it listed, seen {mine[0]['lastSeenAt']}"
        )

    def pick_the_player(self) -> None:
        pick = {"id": self.player["id"], "session": self.session_id}
        picked = self.browser.call("PUT", "/api/v1/profile", pick)
        self.expect(picked, 200, "picking the player")
        profile = self.browser.call("GET", "/api/v1/profile")
        self.expect(profile, 200, "the profile after picking")
        self.check(
            picked.body == self.player and profile.body == self.player,
            f"the profile isn't the player who was picked: {profile.body}",
        )
        self.done(f"picked {self.nickname}, and the profile says they are playing")

    def send_the_session(self) -> None:
        session = {
            "device": self.device_id,
            "player": self.player["id"],
            "startedAt": self.now_as_javascript_writes_it(),
        }
        path = f"/api/v1/sessions/{self.session_id}"
        self.expect(self.browser.call("PUT", path, session), 204, "sending a session")
        self.expect(self.browser.call("PUT", path, session), 204, "sending it twice")
        self.done("sent the session the pick started, twice, and both were taken")

    def send_a_run(self) -> None:
        run = {
            "session": DeviceMadeId.new("ses"),
            "room": None,
            "game": self.game,
            "version": "v0.0.1",
            "startedAt": self.as_javascript_writes(self.run_started),
        }
        path = f"/api/v1/runs/{self.run_id}"
        too_early = self.browser.call("PUT", path, run)
        self.expect(too_early, 404, "a run whose session was never sent")
        run["session"] = self.session_id
        self.expect(self.browser.call("PUT", path, run), 204, "sending a run")
        self.expect(self.browser.call("PUT", path, run), 204, "sending it twice")
        self.done(
            "a run was refused until it named a session the API has, then taken twice"
        )

    def send_events_out_of_order(self) -> None:
        path = f"/api/v1/runs/{self.run_id}/events"
        started = self.event(1, "level", level="maze", outcome="started")
        answer = self.answer(2, picked="54", ms=4210)
        power_up = self.event(3, "power-up", item="mushroom", worth={"lives": 1})
        passed = self.event(4, "level", level="maze", outcome="passed")
        finish = self.event(
            5, "finish", outcome="won", score=1200, stats={"goblins": 12}
        )
        no_id = {"seq": 6, "at": self.now_as_javascript_writes_it(), "type": "level"}
        rival = self.answer(2, picked="56", ms=900)

        first = self.browser.call("POST", path, {"events": [passed, answer]})
        self.expect(first, 200, "sending the later events first")
        self.check(
            first.body == {"accepted": 2, "setAside": []},
            f"two events sent out of order weren't both accepted: {first.body}",
        )
        rest = [finish, started, power_up, answer, no_id]
        second = self.browser.call("POST", path, {"events": rest})
        self.expect(second, 200, "sending the rest, with a repeat and a broken one")
        aside = second.body["setAside"]
        self.check(
            second.body["accepted"] == 4 and len(aside) == 1 and aside[0]["id"] is None,
            f"the second batch wasn't four accepted and one set aside: {second.body}",
        )
        clash = self.browser.call("POST", path, {"events": [rival]})
        self.expect(clash, 200, "sending a second event on a taken seq")
        self.check(
            clash.body["accepted"] == 0
            and clash.body["setAside"][0]["id"] == rival["id"],
            f"a second event on seq 2 wasn't set aside: {clash.body}",
        )
        self.done(
            "sent five events out of order with a type and a skill nobody declared; "
            f"the broken one was set aside: {aside[0]['reason']}"
        )

    def save_and_load(self) -> None:
        saves = f"/api/v1/players/{self.player['id']}/games/{self.game}/saves"
        newest_id = DeviceMadeId.new("sav")
        newest = {
            "session": self.session_id,
            "savedAt": self.now_as_javascript_writes_it(),
            "data": {"chapter": "bridge"},
        }
        from_yesterday = {
            "session": self.session_id,
            "savedAt": self.as_javascript_writes(datetime.now(UTC) - timedelta(days=1)),
            "data": {"chapter": "gate"},
        }
        nothing_yet = self.browser.call("GET", f"{saves}/current")
        self.expect(nothing_yet, 404, "loading before anything was saved")
        saved = self.browser.call("PUT", f"{saves}/{newest_id}", newest)
        self.expect(saved, 200, "saving")
        late = self.browser.call(
            "PUT", f"{saves}/{DeviceMadeId.new('sav')}", from_yesterday
        )
        self.expect(late, 200, "sending yesterday's save late")
        loaded = self.browser.call("GET", f"{saves}/current")
        self.expect(loaded, 200, "loading")
        self.check(
            late.body["id"] == newest_id
            and loaded.body["id"] == newest_id
            and loaded.body["data"] == {"chapter": "bridge"},
            f"yesterday's save replaced today's: {loaded.body}",
        )
        self.done("saved, sent an older save late, and loaded the newer one back")

    def read_the_report(self) -> None:
        player = f"/api/v1/players/{self.player['id']}"
        zone, offset = (
            self.A_DAY_AHEAD if self.run_started.hour >= 10 else self.A_DAY_BEHIND
        )
        moved = self.browser.call("PATCH", player, {"timeZone": zone})
        self.expect(moved, 200, "saying where the player lives")
        self.player = moved.body
        here = self.run_started.date()
        there = self.their_day = self.run_started.astimezone(offset).date()
        their_day = self.browser.call("GET", f"{player}/report?from={there}&to={there}")
        self.expect(their_day, 200, "the report for the day the run started")
        report = their_day.body
        self.check(
            report["runs"] == 1
            and [self.without_seconds(game) for game in report["games"]]
            == [{"game": self.game, **self.HOW_THE_GAME_WENT}]
            and report["skills"] == [self.THE_SKILL_PRACTISED],
            f"the report isn't one run won, with one answer missed: {report}",
        )
        our_day = self.browser.call("GET", f"{player}/report?from={here}&to={here}")
        self.expect(our_day, 200, "the report for the same date in UTC")
        self.check(
            our_day.body == self.NOTHING_PLAYED,
            f"{here} in UTC was taken for {here} in {zone}: {our_day.body}",
        )
        all_time = self.browser.call("GET", f"{player}/report")
        self.expect(all_time, 200, "the report with no dates")
        self.check(
            all_time.body == report, f"all time isn't that one day: {all_time.body}"
        )
        day_before = there - timedelta(days=1)
        backwards = self.browser.call(
            "GET", f"{player}/report?from={there}&to={day_before}"
        )
        self.expect(backwards, 422, "a report that ends before it starts")
        self.done(
            f"read the report: the run was won on {there} in {zone}, and the late "
            "events and the one set aside were counted the right way"
        )

    def read_the_leaderboard(self) -> None:
        board = f"/api/v1/games/{self.game}/leaders"
        here, there = self.run_started.date(), self.their_day
        by_score = self.browser.call("GET", board)
        self.expect(by_score, 200, "the leaderboard")
        leaders = by_score.body["leaders"]
        self.check(
            len(leaders) == 1
            and leaders[0]["player"] == self.player
            and leaders[0]["value"] == 1200
            and self.TIME.fullmatch(leaders[0]["at"]) is not None,
            f"the board isn't this player alone on 1200: {by_score.body}",
        )
        for by, value in (("score", 1200), ("wins", 1), ("stats.goblins", 12)):
            ranked = self.browser.call("GET", f"{board}?by={by}")
            self.expect(ranked, 200, f"the leaderboard by {by}")
            self.check(
                [leader["value"] for leader in ranked.body["leaders"]] == [value],
                f"the board by {by} isn't one player on {value}: {ranked.body}",
            )
        their_day = self.browser.call("GET", f"{board}?from={there}&to={there}")
        self.expect(their_day, 200, "the leaderboard for the day the run started")
        self.check(
            their_day.body == by_score.body,
            f"the board for {there} isn't the same one player: {their_day.body}",
        )
        our_day = self.browser.call("GET", f"{board}?from={here}&to={here}")
        self.expect(our_day, 200, "the leaderboard for the same date in UTC")
        self.check(
            our_day.body == {"leaders": []},
            f"{here} in UTC was taken for the player's {here}: {our_day.body}",
        )
        unknown = self.browser.call("GET", f"{board}?by=points")
        self.expect(unknown, 422, "a leaderboard by something it doesn't know")
        self.done(
            "read the leaderboard: this player leads by score, by wins and by a "
            f"stat, on {there} where they live and not on {here} in UTC"
        )

    def be_refused_from_another_site(self) -> None:
        pick = {"id": self.player["id"], "session": DeviceMadeId.new("ses")}
        elsewhere = self.browser.call(
            "PUT", "/api/v1/profile", pick, origin=self.ANOTHER_SITE
        )
        self.expect(elsewhere, 403, "a write from another site")
        stranger = self.browser.call("GET", "/api/v1/players", send_cookies=False)
        self.expect(stranger, 401, "a call from a browser that hasn't joined")
        self.done(
            "a write from another site and a browser that hasn't joined are refused"
        )

    def stop_playing(self) -> None:
        stopped = self.browser.call("DELETE", "/api/v1/profile")
        self.expect(stopped, 204, "stopping")
        profile = self.browser.call("GET", "/api/v1/profile")
        self.expect(profile, 401, "the profile after stopping")
        self.done("stopped playing, and nobody is playing again")

    def expect(self, response: ArcadeResponse, status: int, what: str) -> None:
        self.check(
            response.status == status,
            f"{what} answered {response.status}, not {status}: {response.body}",
        )

    def event(self, seq: int, kind: str, **data: Any) -> dict[str, Any]:
        return {
            "id": DeviceMadeId.new("evt"),
            "seq": seq,
            "at": self.now_as_javascript_writes_it(),
            "type": kind,
            **data,
        }

    def answer(self, seq: int, picked: str, ms: int) -> dict[str, Any]:
        asked = {"question": "7 × 8", "choices": ["54", "56"], "correct": "56"}
        return self.event(
            seq,
            "answer",
            skill="made-up.skill",
            **asked,
            picked=picked,
            attempt=1,
            ms=ms,
        )

    def now_as_javascript_writes_it(self) -> str:
        return self.as_javascript_writes(datetime.now(UTC))

    @staticmethod
    def as_javascript_writes(moment: datetime) -> str:
        return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")

    @staticmethod
    def without_seconds(game: dict[str, Any]) -> dict[str, Any]:
        return {name: value for name, value in game.items() if name != "seconds"}

    @staticmethod
    def check(passed: bool, complaint: str) -> None:
        if not passed:
            raise StepFailed(complaint)

    @staticmethod
    def done(what: str) -> None:
        print(f"ok    {what}")
