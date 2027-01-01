from collections.abc import Callable

import pytest
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.players.services import PlayerRoster


@pytest.mark.django_db
class TestChangePlayer:
    @pytest.fixture
    def another_groups_player(self) -> Player:
        return Player.objects.create(group=Group.objects.create(), nickname="Vega")

    @staticmethod
    def path_for(player_id: str) -> str:
        return f"/api/v1/players/{player_id}"

    @staticmethod
    def change(browser: Client, player_id: str, body: object) -> object:
        return browser.patch(
            TestChangePlayer.path_for(player_id),
            data=body,
            content_type="application/json",
        )

    def test_changing_returns_the_player_as_it_now_is(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = self.change(as_device(device), player.id, {"nickname": " Nova "})

        assert response.status_code == 200
        assert response.json() == {
            "id": player.id,
            "nickname": "Nova",
            "avatar": {},
            "timeZone": "UTC",
            "points": 0,
        }
        player.refresh_from_db()
        assert player.nickname == "Nova"

    def test_changing_the_avatar_replaces_all_of_it(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        hat_and_staff = {
            "head": {"item": "head.wizard-hat", "color": "#6a3fa0"},
            "hand": {"item": "hand.oak-staff"},
        }
        staff_only = {"hand": {"item": "hand.oak-staff"}}

        self.change(browser, player.id, {"avatar": hat_and_staff})
        response = self.change(browser, player.id, {"avatar": staff_only})

        assert response.status_code == 200
        assert response.json()["avatar"] == staff_only
        player.refresh_from_db()
        assert player.avatar == staff_only

    def test_a_bodys_number_is_kept(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        numbered = {"body": {"item": "body.round", "number": 12}}

        response = self.change(browser, player.id, {"avatar": numbered})

        assert response.status_code == 200
        assert response.json()["avatar"] == numbered
        player.refresh_from_db()
        assert player.avatar == numbered

    def test_a_bodys_height_and_width_are_kept(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        sized = {"body": {"item": "body.round", "tall": 120, "wide": 110}}

        response = self.change(browser, player.id, {"avatar": sized})

        assert response.status_code == 200
        assert response.json()["avatar"] == sized
        player.refresh_from_db()
        assert player.avatar == sized

    def test_changing_something_else_leaves_the_avatar_on(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        hat = {"head": {"item": "head.wizard-hat"}}

        self.change(browser, player.id, {"avatar": hat})
        response = self.change(browser, player.id, {"nickname": "Nova"})

        assert response.json()["avatar"] == hat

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
        assert response.json() == {
            "id": player.id,
            "nickname": "Comet",
            "avatar": {},
            "timeZone": "UTC",
            "points": 0,
        }

    @pytest.mark.parametrize(
        ("body", "sentence"),
        [
            ({"nickname": None}, "nickname must be text"),
            ({"nickname": ""}, "nickname must be 1 to 20 characters"),
            ({"avatar": None}, "avatar must be an object"),
            ({"avatar": {"hat": "wizard"}}, "avatar.hat needs an item"),
            (
                {"avatar": {"head": {"item": "hand.oak-staff"}}},
                "avatar.head.item must start with its slot, as head.<name>",
            ),
            (
                {"avatar": {"body": {"item": "body.round", "tall": 300}}},
                "avatar.body.tall must be a whole number from 50 to 200",
            ),
            (
                {"avatar": {"head": {"item": "head.wizard-hat", "wide": 120}}},
                "avatar.head can't have wide: only the body has a size",
            ),
            (
                {"avatar": {"body": {"item": "body.round", "number": 100}}},
                "avatar.body.number must be a whole number from 0 to 99",
            ),
            (
                {"avatar": {"top": {"item": "top.jersey", "number": 12}}},
                "avatar.top can't have number: only the body has a number",
            ),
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

    def test_changing_only_the_time_zone_leaves_the_rest(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = self.change(
            as_device(device), player.id, {"timeZone": "Europe/London"}
        )

        assert response.status_code == 200
        assert response.json() == {
            "id": player.id,
            "nickname": "Comet",
            "avatar": {},
            "timeZone": "Europe/London",
            "points": 0,
        }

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
