import re
import secrets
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
        self.nickname = f"Comet {secrets.token_hex(3)}"
        self.player: dict[str, Any] = {}

    def run(self) -> None:
        self.join_the_arcade()
        self.find_nobody_playing_yet()
        self.add_a_player()
        self.name_this_device()
        self.pick_the_player()
        self.be_refused_from_another_site()
        self.stop_playing()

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
        pick = {"id": self.player["id"], "session": DeviceMadeId.new("ses")}
        picked = self.browser.call("PUT", "/api/v1/profile", pick)
        self.expect(picked, 200, "picking the player")
        profile = self.browser.call("GET", "/api/v1/profile")
        self.expect(profile, 200, "the profile after picking")
        self.check(
            picked.body == self.player and profile.body == self.player,
            f"the profile isn't the player who was picked: {profile.body}",
        )
        self.done(f"picked {self.nickname}, and the profile says they are playing")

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

    @staticmethod
    def check(passed: bool, complaint: str) -> None:
        if not passed:
            raise StepFailed(complaint)

    @staticmethod
    def done(what: str) -> None:
        print(f"ok    {what}")
