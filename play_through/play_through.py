import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from play_through.arcade_browser import ArcadeBrowser
from play_through.arcade_response import ArcadeResponse
from play_through.device_made_id import DeviceMadeId
from play_through.step_failed import StepFailed


class PlayThrough:
    ID = re.compile(r"[a-z]{3}_[0-9A-Za-z]{24}")
    TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
    ANOTHER_SITE = "https://not-the-arcade.example"

    def __init__(self, browser: ArcadeBrowser) -> None:
        self.browser = browser
        self.device_id = DeviceMadeId.new("dev")
        self.session_id = DeviceMadeId.new("ses")
        self.run_id = DeviceMadeId.new("run")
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
            "game": "made-up-game",
            "version": "v0.0.1",
            "startedAt": self.now_as_javascript_writes_it(),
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
        answer = self.event(2, "answer", skill="made-up.skill", picked="54", ms=4210)
        power_up = self.event(3, "power-up", item="mushroom", worth={"lives": 1})
        passed = self.event(4, "level", level="maze", outcome="passed")
        finish = self.event(5, "finish", outcome="won", score=1200)
        no_id = {"seq": 6, "at": self.now_as_javascript_writes_it(), "type": "level"}
        rival = self.event(2, "answer", skill="made-up.skill", picked="56", ms=900)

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
        saves = f"/api/v1/players/{self.player['id']}/games/made-up-game/saves"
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

    def now_as_javascript_writes_it(self) -> str:
        return self.as_javascript_writes(datetime.now(UTC))

    @staticmethod
    def as_javascript_writes(moment: datetime) -> str:
        return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")

    @staticmethod
    def check(passed: bool, complaint: str) -> None:
        if not passed:
            raise StepFailed(complaint)

    @staticmethod
    def done(what: str) -> None:
        print(f"ok    {what}")
