from collections.abc import Callable

import pytest
from django.conf import settings
from django.http import HttpRequest
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from conduit.core.errors import ErrorResponse
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.services import Profile
from conduit.devices.auth import DeviceAuth
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestShowProfile:
    PATH = "/api/v1/profile"
    NOT_JOINED = {"error": DeviceAuth.NOT_JOINED}
    NOBODY_PLAYING = {"error": Profile.NOBODY_PLAYING}

    @staticmethod
    def start_playing(device: Device, player: Player) -> None:
        device.current_player = player
        device.save()

    def test_returns_the_player_in_the_contracts_shape(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        self.start_playing(device, player)

        response = as_device(device).get(self.PATH)

        assert response.status_code == 200
        assert response["Content-Type"].startswith("application/json")
        assert response.json() == {
            "id": player.id,
            "nickname": "Comet",
            "avatar": {},
            "timeZone": "UTC",
            "points": 0,
        }

    def test_returns_whatever_avatar_is_stored(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        player.avatar = {"hat": "wizard"}
        player.save()
        self.start_playing(device, player)

        assert as_device(device).get(self.PATH).json()["avatar"] == {"hat": "wizard"}

    def test_is_401_when_nobody_is_playing(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = as_device(device).get(self.PATH)

        assert response.status_code == 401
        assert response.json() == self.NOBODY_PLAYING

    def test_is_401_for_a_device_that_hasnt_joined(self, client: Client) -> None:
        response = client.get(self.PATH)

        assert response.status_code == 401
        assert response.json() == self.NOT_JOINED

    def test_is_401_for_a_device_id_sent_without_its_signature(
        self, client: Client, device: Device, player: Player
    ) -> None:
        self.start_playing(device, player)
        client.cookies[settings.DEVICE_COOKIE_NAME] = device.id

        response = client.get(self.PATH)

        assert response.status_code == 401
        assert response.json() == self.NOT_JOINED

    def test_the_cookie_decides_who_is_playing_not_the_request(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        someone_else = Player.objects.create(group=group, nickname="Nova")
        self.start_playing(device, player)

        response = as_device(device).get(
            self.PATH, {"id": someone_else.id, "player": someone_else.id}
        )

        assert response.json()["id"] == player.id

    def test_each_device_has_its_own_player(
        self,
        as_device: Callable[[Device], Client],
        group: Group,
        device: Device,
        player: Player,
    ) -> None:
        laptop = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )
        nova = Player.objects.create(group=group, nickname="Nova")
        self.start_playing(device, player)
        self.start_playing(laptop, nova)

        assert as_device(device).get(self.PATH).json()["nickname"] == "Comet"
        assert as_device(laptop).get(self.PATH).json()["nickname"] == "Nova"

    def test_a_device_in_another_group_doesnt_see_this_groups_player(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        another_group = Group.objects.create()
        their_device = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=another_group
        )
        self.start_playing(device, player)

        assert as_device(their_device).get(self.PATH).json() == self.NOBODY_PLAYING

    def test_takes_four_queries_the_device_marking_it_seen_and_the_players_points(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        django_assert_num_queries: DjangoAssertNumQueries,
    ) -> None:
        self.start_playing(device, player)
        browser = as_device(device)

        # Their points take two: what they earned, and what they spent.
        with django_assert_num_queries(4):
            browser.get(self.PATH)

    def test_doesnt_take_a_post(self, lobby: Client) -> None:
        response = lobby.post(self.PATH, data={}, content_type="application/json")

        assert response.status_code == 405
        assert set(response["Allow"].split(", ")) == {"GET", "PUT", "DELETE"}
        assert response.json() == {"error": ErrorResponse.default_message(405)}

    def test_a_trailing_slash_is_a_different_address(self, client: Client) -> None:
        response = client.get(f"{self.PATH}/")

        assert response.status_code == 404
        assert response.json() == {"error": ErrorResponse.default_message(404)}

    def test_a_crash_is_a_500_that_doesnt_say_why(
        self, client: Client, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def crash(self: DeviceAuth, request: HttpRequest) -> None:
            raise RuntimeError("the secret reason")

        monkeypatch.setattr(DeviceAuth, "__call__", crash)
        client.raise_request_exception = False

        response = client.get(self.PATH)

        assert response.status_code == 500
        assert response.json() == {"error": ErrorResponse.default_message(500)}
