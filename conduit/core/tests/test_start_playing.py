from collections.abc import Callable

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.services import Profile, SessionRecorder
from conduit.devices.auth import DeviceAuth
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestStartPlaying:
    PATH = "/api/v1/profile"
    NOT_JOINED = {"error": DeviceAuth.NOT_JOINED}
    NOBODY_PLAYING = {"error": Profile.NOBODY_PLAYING}

    @staticmethod
    def new_session_id() -> str:
        return PrefixedId.generate(IdPrefix.SESSION)

    @staticmethod
    def pick(browser: Client, player_id: str, session_id: str) -> object:
        return browser.put(
            TestStartPlaying.PATH,
            data={"id": player_id, "session": session_id},
            content_type="application/json",
        )

    def test_picking_a_player_is_200_and_the_player(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = self.pick(as_device(device), player.id, self.new_session_id())

        assert response.status_code == 200
        assert response.json() == {
            "id": player.id,
            "nickname": "Comet",
            "avatar": {},
            "timeZone": "UTC",
            "points": 0,
        }

    def test_picking_a_player_is_who_the_profile_then_returns(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)

        self.pick(browser, player.id, self.new_session_id())

        assert browser.get(self.PATH).json()["id"] == player.id

    def test_picking_a_player_records_the_session(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        session_id = self.new_session_id()

        self.pick(as_device(device), player.id, session_id)

        session = Session.objects.get()
        assert (session.id, session.device, session.player) == (
            session_id,
            device,
            player,
        )

    def test_picking_again_with_the_same_session_changes_nothing(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser, session_id = as_device(device), self.new_session_id()
        self.pick(browser, player.id, session_id)
        first_start = Session.objects.get().started_at

        response = self.pick(browser, player.id, session_id)

        assert response.status_code == 200
        assert Session.objects.get().started_at == first_start

    def test_someone_else_picking_themselves_takes_over_the_device(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")
        browser = as_device(device)
        self.pick(browser, player.id, self.new_session_id())

        self.pick(browser, nova.id, self.new_session_id())

        assert browser.get(self.PATH).json()["nickname"] == "Nova"
        assert Session.objects.count() == 2

    def test_picking_a_player_renews_the_devices_cookie(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = self.pick(as_device(device), player.id, self.new_session_id())

        cookie = response.cookies[settings.DEVICE_COOKIE_NAME]
        assert DeviceCookie(cookie.value).device_id == device.id
        assert cookie["max-age"] == settings.DEVICE_COOKIE_MAX_AGE.total_seconds()

    def test_a_session_someone_else_used_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")
        browser, session_id = as_device(device), self.new_session_id()
        self.pick(browser, player.id, session_id)

        response = self.pick(browser, nova.id, session_id)

        assert response.status_code == 422
        assert response.json() == {"error": SessionRecorder.TAKEN}
        assert browser.get(self.PATH).json()["id"] == player.id

    def test_picking_another_groups_player_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        response = self.pick(as_device(device), outsider.id, self.new_session_id())

        assert response.status_code == 404
        assert not Session.objects.exists()

    def test_a_pick_that_doesnt_match_is_422_and_says_why(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        cases = [
            ({"session": self.new_session_id()}, "id is missing"),
            ({"id": player.id}, "session is missing"),
            (
                {"id": "Comet", "session": self.new_session_id()},
                "“Comet” is not a player id",
            ),
            ({"id": player.id, "session": "first"}, "“first” is not a session id"),
            ({"id": player.id, "session": player.id}, None),
        ]

        for body, sentence in cases:
            response = browser.put(
                self.PATH, data=body, content_type="application/json"
            )

            assert response.status_code == 422
            assert sentence is None or response.json() == {"error": sentence}
        assert browser.get(self.PATH).json() == self.NOBODY_PLAYING

    def test_picking_needs_a_device_that_has_joined(
        self, lobby: Client, player: Player
    ) -> None:
        response = self.pick(lobby, player.id, self.new_session_id())

        assert response.status_code == 401
        assert response.json() == self.NOT_JOINED

    def test_picking_from_another_site_is_403(
        self, client: Client, device: Device, player: Player
    ) -> None:
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = self.pick(client, player.id, self.new_session_id())

        assert response.status_code == 403
        device.refresh_from_db()
        assert device.current_player is None
