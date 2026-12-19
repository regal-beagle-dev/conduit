from collections.abc import Callable

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.play.models import Session
from conduit.play.services import Profile
from conduit.players.models import Player


@pytest.mark.django_db
class TestStopPlaying:
    PATH = "/api/v1/profile"
    NOBODY_PLAYING = {"error": Profile.NOBODY_PLAYING}

    @staticmethod
    def start_playing(device: Device, player: Player) -> None:
        device.current_player = player
        device.save()

    @staticmethod
    def new_session_id() -> str:
        return PrefixedId.generate(IdPrefix.SESSION)

    @staticmethod
    def pick(browser: Client, player_id: str, session_id: str) -> object:
        return browser.put(
            TestStopPlaying.PATH,
            data={"id": player_id, "session": session_id},
            content_type="application/json",
        )

    def test_stopping_is_204_and_then_nobody_is_playing(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        self.pick(browser, player.id, self.new_session_id())

        response = browser.delete(self.PATH)

        assert response.status_code == 204
        assert response.content == b""
        assert browser.get(self.PATH).json() == self.NOBODY_PLAYING

    def test_stopping_keeps_the_session_that_was_played(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        self.pick(browser, player.id, self.new_session_id())

        browser.delete(self.PATH)

        assert Session.objects.count() == 1

    def test_stopping_when_nobody_is_playing_is_still_204(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        assert as_device(device).delete(self.PATH).status_code == 204

    def test_stopping_needs_a_device_that_has_joined(self, lobby: Client) -> None:
        assert lobby.delete(self.PATH).status_code == 401

    def test_stopping_from_another_site_is_403(
        self, client: Client, device: Device, player: Player
    ) -> None:
        self.start_playing(device, player)
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = client.delete(self.PATH)

        assert response.status_code == 403
        device.refresh_from_db()
        assert device.current_player == player
