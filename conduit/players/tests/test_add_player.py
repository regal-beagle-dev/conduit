from collections.abc import Callable

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.errors import ErrorResponse
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.players.models import Player
from conduit.players.services import PlayerRoster


@pytest.mark.django_db
class TestAddPlayer:
    LIST = "/api/v1/players"

    @staticmethod
    def add(browser: Client, body: object) -> object:
        return browser.post(
            TestAddPlayer.LIST, data=body, content_type="application/json"
        )

    def test_adding_is_201_and_the_new_player(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.add(as_device(device), {"nickname": " Comet ", "avatar": {}})

        assert response.status_code == 201
        added = Player.objects.get()
        assert added.group == device.group
        assert PrefixedId.is_valid(added.id, IdPrefix.PLAYER)
        assert response.json() == {
            "id": added.id,
            "nickname": "Comet",
            "avatar": {},
            "timeZone": "UTC",
            "points": 0,
        }

    def test_adding_with_a_time_zone_keeps_it(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.add(
            as_device(device), {"nickname": "Comet", "timeZone": "America/New_York"}
        )

        assert response.status_code == 201
        assert response.json()["timeZone"] == "America/New_York"
        assert Player.objects.get().time_zone == "America/New_York"

    def test_adding_with_a_time_zone_the_world_doesnt_have_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.add(
            as_device(device), {"nickname": "Comet", "timeZone": "New York"}
        )

        assert response.status_code == 422
        assert response.json() == {
            "error": "timeZone must be a time zone's name, such as America/New_York"
        }
        assert not Player.objects.exists()

    def test_adding_with_an_avatar_dresses_the_player(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        avatar = {
            "body": {"item": "body.round", "color": "#c98a5e"},
            "top": {"item": "top.tee", "color": "#d62828"},
        }

        response = self.add(as_device(device), {"nickname": "Comet", "avatar": avatar})

        assert response.status_code == 201
        assert response.json()["avatar"] == avatar
        assert Player.objects.get().avatar == avatar

    def test_adding_without_an_avatar_gives_the_player_an_empty_one(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.add(as_device(device), {"nickname": "Comet"})

        assert response.status_code == 201
        assert response.json()["avatar"] == {}
        assert Player.objects.get().avatar == {}

    @pytest.mark.parametrize(
        ("body", "sentence"),
        [
            ({"avatar": {}}, "nickname is missing"),
            ({"nickname": "  ", "avatar": {}}, "nickname must be 1 to 20 characters"),
            (
                {"nickname": "c" * 21, "avatar": {}},
                "nickname must be 1 to 20 characters",
            ),
            ({"nickname": 7, "avatar": {}}, "nickname must be text"),
            (
                {"nickname": "Comet", "avatar": {"hat": "wizard"}},
                "avatar.hat needs an item",
            ),
            ({"nickname": "Comet", "avatar": []}, "avatar must be an object"),
            ([], "nickname is missing"),
        ],
    )
    def test_a_player_that_doesnt_match_is_422_and_says_why(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        body: object,
        sentence: str,
    ) -> None:
        response = self.add(as_device(device), body)

        assert response.status_code == 422
        assert response.json() == {"error": sentence}
        assert not Player.objects.exists()

    def test_adding_with_no_body_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.add(as_device(device), "")

        assert response.status_code == 422
        assert response.json() == {"error": "The request needs a JSON body"}

    def test_adding_with_a_body_that_isnt_json_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.add(as_device(device), "nickname=Comet")

        assert response.status_code == 422
        assert response.json() == {"error": "The request body isn't JSON"}

    def test_adding_a_nickname_someone_has_is_422(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = self.add(as_device(device), {"nickname": "comet", "avatar": {}})

        assert response.status_code == 422
        assert response.json() == {"error": PlayerRoster.NICKNAME_TAKEN}
        assert Player.objects.count() == 1

    def test_adding_ignores_an_id_the_lobby_made_up(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        made_up = PrefixedId.generate(IdPrefix.PLAYER)

        response = self.add(
            as_device(device),
            {"id": made_up, "nickname": "Comet", "avatar": {}, "timeZone": "UTC"},
        )

        assert response.status_code == 201
        assert response.json()["id"] != made_up

    def test_adding_with_a_body_over_a_megabyte_is_413(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        too_big = {"nickname": "Comet", "padding": "x" * (1024 * 1024)}

        response = self.add(as_device(device), too_big)

        assert response.status_code == 413
        assert response.json() == {"error": ErrorResponse.default_message(413)}
        assert not Player.objects.exists()

    def test_adding_needs_a_device_that_has_joined(self, lobby: Client) -> None:
        response = self.add(lobby, {"nickname": "Comet", "avatar": {}})

        assert response.status_code == 401
        assert not Player.objects.exists()

    def test_adding_from_another_site_is_403(
        self, client: Client, device: Device
    ) -> None:
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = self.add(client, {"nickname": "Comet", "avatar": {}})

        assert response.status_code == 403
        assert not Player.objects.exists()
