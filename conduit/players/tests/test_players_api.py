from collections.abc import Callable

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.players.services import PlayerRoster


@pytest.mark.django_db
class TestPlayersApi:
    LIST = "/api/v1/players"

    @pytest.fixture
    def another_groups_player(self) -> Player:
        return Player.objects.create(group=Group.objects.create(), nickname="Vega")

    @staticmethod
    def path_for(player_id: str) -> str:
        return f"/api/v1/players/{player_id}"

    @staticmethod
    def add(browser: Client, body: object) -> object:
        return browser.post(
            TestPlayersApi.LIST, data=body, content_type="application/json"
        )

    @staticmethod
    def change(browser: Client, player_id: str, body: object) -> object:
        return browser.patch(
            TestPlayersApi.path_for(player_id),
            data=body,
            content_type="application/json",
        )

    def test_listing_returns_the_groups_players_in_the_order_they_were_added(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
        another_groups_player: Player,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")

        response = as_device(device).get(self.LIST)

        assert response.status_code == 200
        assert response.json() == {
            "players": [
                {"id": player.id, "nickname": "Comet", "avatar": {}},
                {"id": nova.id, "nickname": "Nova", "avatar": {}},
            ]
        }

    def test_listing_is_an_empty_list_before_anyone_is_added(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        assert as_device(device).get(self.LIST).json() == {"players": []}

    def test_listing_needs_a_device_that_has_joined(self, client: Client) -> None:
        assert client.get(self.LIST).status_code == 401

    def test_adding_is_201_and_the_new_player(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.add(as_device(device), {"nickname": " Comet ", "avatar": {}})

        assert response.status_code == 201
        added = Player.objects.get()
        assert added.group == device.group
        assert PrefixedId.is_valid(added.id, IdPrefix.PLAYER)
        assert response.json() == {"id": added.id, "nickname": "Comet", "avatar": {}}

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
            ({"nickname": "Comet", "avatar": {"hat": "wizard"}}, "avatar must be {}"),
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
            as_device(device), {"id": made_up, "nickname": "Comet", "avatar": {}}
        )

        assert response.status_code == 201
        assert response.json()["id"] != made_up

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

    def test_changing_returns_the_player_as_it_now_is(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = self.change(as_device(device), player.id, {"nickname": " Nova "})

        assert response.status_code == 200
        assert response.json() == {"id": player.id, "nickname": "Nova", "avatar": {}}
        player.refresh_from_db()
        assert player.nickname == "Nova"

    @pytest.mark.parametrize("body", [{}, {"avatar": {}}])
    def test_changing_leaves_alone_what_it_isnt_given(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        body: dict[str, object],
    ) -> None:
        response = self.change(as_device(device), player.id, body)

        assert response.status_code == 200
        assert response.json() == {"id": player.id, "nickname": "Comet", "avatar": {}}

    @pytest.mark.parametrize(
        ("body", "sentence"),
        [
            ({"nickname": None}, "nickname must be text"),
            ({"nickname": ""}, "nickname must be 1 to 20 characters"),
            ({"avatar": None}, "avatar must be {}"),
            ({"avatar": {"hat": "wizard"}}, "avatar must be {}"),
        ],
    )
    def test_a_change_that_doesnt_match_is_422_and_says_why(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        body: dict[str, object],
        sentence: str,
    ) -> None:
        response = self.change(as_device(device), player.id, body)

        assert response.status_code == 422
        assert response.json() == {"error": sentence}

    def test_changing_to_a_nickname_someone_has_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")

        response = self.change(as_device(device), nova.id, {"nickname": "COMET"})

        assert response.status_code == 422
        assert response.json() == {"error": PlayerRoster.NICKNAME_TAKEN}

    def test_changing_another_groups_player_is_404(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        another_groups_player: Player,
    ) -> None:
        response = self.change(
            as_device(device), another_groups_player.id, {"nickname": "Mine"}
        )

        assert response.status_code == 404
        another_groups_player.refresh_from_db()
        assert another_groups_player.nickname == "Vega"

    def test_changing_a_player_that_doesnt_exist_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        nobody = PrefixedId.generate(IdPrefix.PLAYER)

        response = self.change(as_device(device), nobody, {"nickname": "Nova"})

        assert response.status_code == 404
        assert "error" in response.json()

    def test_changing_with_an_id_that_isnt_a_player_id_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.change(as_device(device), device.id, {"nickname": "Nova"})

        assert response.status_code == 422
        assert response.json() == {"error": f"“{device.id}” is not a player id"}

    def test_changing_needs_a_device_that_has_joined(
        self, lobby: Client, player: Player
    ) -> None:
        assert self.change(lobby, player.id, {"nickname": "Nova"}).status_code == 401
