import secrets
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from play_through.arcade_browser import ArcadeBrowser
from play_through.device_made_id import DeviceMadeId
from play_through.step_failed import StepFailed
from play_through.story import Story


class PlayThrough(Story):
    ANOTHER_SITE = "https://not-the-arcade.example"
    A_DAY_AHEAD = ("Pacific/Kiritimati", timezone(timedelta(hours=14)))
    A_DAY_BEHIND = ("Pacific/Pago_Pago", timezone(timedelta(hours=-11)))
    NOTHING_PLAYED = {"runs": 0, "seconds": 0, "games": [], "skills": []}
    ITEM_WON = "head.party-hat"
    POINTS_EARNED = 60
    ITEM_BOUGHT = ("waist.belt", 20)
    NOBODYS_PINS = ("0000", "0001")
    ADJUSTED = {"speed.divide": "fast", "questions": 12}
    ADJUSTED_FOR_ONE = {"speed.divide": "slow"}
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

    def __init__(self, browser: ArcadeBrowser, pin: str | None = None) -> None:
        self.browser = browser
        self.pin = pin
        self.device_id = DeviceMadeId.new("dev")
        self.session_id = DeviceMadeId.new("ses")
        self.run_id = DeviceMadeId.new("run")
        self.run_started = datetime.now(UTC)
        self.game = f"made-up-{secrets.token_hex(3)}"
        self.their_day = self.run_started.date()
        self.nickname = f"Comet {secrets.token_hex(3)}"
        self.player: dict[str, Any] = {}
        self.newest_save_id = DeviceMadeId.new("sav")

    def run(self) -> None:
        self.read_the_description()
        self.join_the_arcade()
        self.find_nobody_playing_yet()
        self.add_a_player()
        self.dress_the_player()
        self.name_this_device()
        self.pick_the_player()
        self.send_the_session()
        self.send_a_run()
        self.send_events_out_of_order()
        self.find_what_was_won()
        self.spend_points()
        self.adjust_the_game()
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

    def dress_the_player(self) -> None:
        player = f"/api/v1/players/{self.player['id']}"
        hat_and_staff = {
            "head": {"item": "head.wizard-hat", "color": "#6a3fa0"},
            "hand": {"item": "hand.oak-staff"},
        }
        dressed = self.browser.call("PATCH", player, {"avatar": hat_and_staff})
        self.expect(dressed, 200, "dressing the player")
        self.check(
            dressed.body["avatar"] == hat_and_staff,
            f"the avatar didn't come back as it was sent: {dressed.body}",
        )
        staff_only = {"hand": hat_and_staff["hand"]}
        hat_off = self.browser.call("PATCH", player, {"avatar": staff_only})
        self.expect(hat_off, 200, "taking the hat off")
        self.check(
            hat_off.body["avatar"] == staff_only,
            f"a slot left out kept its item: {hat_off.body}",
        )
        staff_on_head = {"head": hat_and_staff["hand"]}
        refused = self.browser.call("PATCH", player, {"avatar": staff_on_head})
        self.expect(refused, 422, "wearing a staff as a hat")
        taller = {
            **staff_only,
            "body": {"item": "body.round", "tall": 120, "wide": 110},
        }
        grown = self.browser.call("PATCH", player, {"avatar": taller})
        self.expect(grown, 200, "making the player taller and wider")
        self.check(
            grown.body["avatar"] == taller,
            f"the body's size didn't come back as it was sent: {grown.body}",
        )
        self.player = grown.body
        self.done(
            f"dressed {self.nickname}, took the hat off, was refused a staff "
            f"worn as a hat ({refused.body['error']}), and made them taller"
        )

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
        award = self.event(5, "award", item=self.ITEM_WON)
        paid = self.event(6, "points", points=self.POINTS_EARNED, **{"for": "A bonus"})
        finish = self.event(
            7, "finish", outcome="won", score=1200, stats={"goblins": 12}
        )
        no_id = {"seq": 8, "at": self.now_as_javascript_writes_it(), "type": "level"}
        rival = self.answer(2, picked="56", ms=900)

        first = self.browser.call("POST", path, {"events": [passed, answer]})
        self.expect(first, 200, "sending the later events first")
        self.check(
            first.body == {"accepted": 2, "setAside": []},
            f"two events sent out of order weren't both accepted: {first.body}",
        )
        rest = [finish, started, power_up, award, paid, answer, no_id]
        second = self.browser.call("POST", path, {"events": rest})
        self.expect(second, 200, "sending the rest, with a repeat and a broken one")
        aside = second.body["setAside"]
        self.check(
            second.body["accepted"] == 6 and len(aside) == 1 and aside[0]["id"] is None,
            f"the second batch wasn't six accepted and one set aside: {second.body}",
        )
        clash = self.browser.call("POST", path, {"events": [rival]})
        self.expect(clash, 200, "sending a second event on a taken seq")
        self.check(
            clash.body["accepted"] == 0
            and clash.body["setAside"][0]["id"] == rival["id"],
            f"a second event on seq 2 wasn't set aside: {clash.body}",
        )
        self.done(
            "sent seven events out of order with a type and a skill nobody declared; "
            f"the broken one was set aside: {aside[0]['reason']}"
        )

    def find_what_was_won(self) -> None:
        held = self.browser.call("GET", f"/api/v1/players/{self.player['id']}/items")
        self.expect(held, 200, "listing what the player has")
        items = held.body["items"]
        self.check(
            len(items) == 1
            and items[0]["item"] == self.ITEM_WON
            and items[0]["how"] == "won"
            and items[0]["game"] == self.game
            and items[0]["note"] is None
            and self.TIME.fullmatch(items[0]["at"]) is not None,
            f"the award didn't give the player its item: {held.body}",
        )
        self.done(f"won a {self.ITEM_WON} in the run, and it is among what they have")

    def spend_points(self) -> None:
        player = f"/api/v1/players/{self.player['id']}"
        item, cost = self.ITEM_BOUGHT
        too_dear = self.browser.call(
            "PUT", f"{player}/items/head.crown", {"cost": self.POINTS_EARNED + 1}
        )
        self.expect(too_dear, 422, "buying what the player can't afford")
        bought = self.browser.call("PUT", f"{player}/items/{item}", {"cost": cost})
        self.expect(bought, 200, "buying an item")
        again = self.browser.call("PUT", f"{player}/items/{item}", {"cost": cost})
        self.expect(again, 200, "buying it a second time")
        self.check(
            bought.body["how"] == "bought"
            and bought.body["cost"] == cost
            and again.body == bought.body,
            f"the purchase didn't come back as the contract lists it: {bought.body}",
        )
        listed = self.browser.call("GET", "/api/v1/players")
        self.expect(listed, 200, "listing players")
        mine = [
            each for each in listed.body["players"] if each["id"] == self.player["id"]
        ]
        self.check(
            len(mine) == 1 and mine[0]["points"] == self.POINTS_EARNED - cost,
            f"the player doesn't have what was earned less what was spent: {mine}",
        )
        self.player = mine[0]
        self.done(
            f"earned {self.POINTS_EARNED} points in the run, was refused a crown: "
            f"{too_dear.body['error']}; then bought a {item} for {cost}, once"
        )

    def adjust_the_game(self) -> None:
        settings = f"/api/v1/games/{self.game}/settings"
        untouched = self.browser.call("GET", settings)
        self.expect(untouched, 200, "a game's settings before anyone changed one")
        arcade = self.browser.call("GET", "/api/v1/settings")
        self.expect(arcade, 200, "the arcade's own settings")
        self.check(
            untouched.body == {"settings": {}}
            and isinstance(arcade.body.get("settings"), dict),
            f"settings aren't an object by key: {untouched.body} {arcade.body}",
        )
        nobodys = next(pin for pin in self.NOBODYS_PINS if pin != self.pin)
        guessed = self.browser.call(
            "PATCH", settings, {"pin": nobodys, "settings": self.ADJUSTED}
        )
        self.expect(guessed, 403, "changing a setting with a PIN that is nobody's")
        if self.pin is None:
            self.done(
                "read the settings, and was refused a change with a made-up PIN: "
                f"{guessed.body['error']}. No PIN was given, so nothing was changed"
            )
            return
        whose = self.browser.call("POST", "/api/v1/pin", {"pin": self.pin})
        self.expect(whose, 200, "asking whose PIN this is")
        changed = self.browser.call(
            "PATCH", settings, {"pin": self.pin, "settings": self.ADJUSTED}
        )
        self.expect(changed, 200, "changing two of the game's settings")
        read_back = self.browser.call("GET", settings)
        self.expect(read_back, 200, "reading them back")
        put_back = self.browser.call(
            "PATCH", settings, {"pin": self.pin, "settings": {"questions": None}}
        )
        self.expect(put_back, 200, "putting one back")
        self.check(
            changed.body == {"settings": self.ADJUSTED}
            and read_back.body == changed.body
            and put_back.body == {"settings": {"speed.divide": "fast"}},
            f"the settings didn't change and go back: {changed.body} {put_back.body}",
        )
        theirs = f"/api/v1/players/{self.player['id']}/games/{self.game}/settings"
        for_them = self.browser.call(
            "PATCH", theirs, {"pin": self.pin, "settings": self.ADJUSTED_FOR_ONE}
        )
        self.expect(for_them, 200, "changing a setting for this player alone")
        everyones = self.browser.call("GET", settings)
        self.expect(everyones, 200, "reading everyone's again")
        self.check(
            for_them.body == {"settings": self.ADJUSTED_FOR_ONE}
            and everyones.body == put_back.body,
            f"one player's setting leaked into everyone's: {everyones.body}",
        )
        self.done(
            f"was refused a change with a made-up PIN, then as {whose.body['name']} "
            "changed two of the game's settings, put one back, and set one for "
            f"{self.nickname} alone"
        )

    def save_and_load(self) -> None:
        saves = f"/api/v1/players/{self.player['id']}/games/{self.game}/saves"
        newest_id = self.newest_save_id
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
