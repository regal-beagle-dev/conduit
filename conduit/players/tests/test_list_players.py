from collections.abc import Callable

import pytest
from django.test import Client

from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestListPlayers:
    LIST = "/api/v1/players"

    @pytest.fixture
    def another_groups_player(self) -> Player:
        return Player.objects.create(group=Group.objects.create(), nickname="Vega")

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
                {
                    "id": player.id,
                    "nickname": "Comet",
                    "avatar": {},
                    "timeZone": "UTC",
                    "points": 0,
                },
                {
                    "id": nova.id,
                    "nickname": "Nova",
                    "avatar": {},
                    "timeZone": "UTC",
                    "points": 0,
                },
            ]
        }

    def test_listing_is_an_empty_list_before_anyone_is_added(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        assert as_device(device).get(self.LIST).json() == {"players": []}

    def test_listing_needs_a_device_that_has_joined(self, client: Client) -> None:
        assert client.get(self.LIST).status_code == 401
