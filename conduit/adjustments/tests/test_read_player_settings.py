from collections.abc import Callable

import pytest
from django.test import Client

from conduit.adjustments.services import GroupSettings
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.users.models import User


@pytest.mark.django_db
class TestReadPlayerSettings:
    @staticmethod
    def path_for(player_id: str) -> str:
        return f"/api/v1/players/{player_id}/settings"

    def test_a_player_nobody_has_adjusted_for_has_none(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).get(self.path_for(player.id))

        assert response.status_code == 200
        assert response.json() == {"settings": {}}

    def test_lists_only_what_was_changed_for_that_player_and_needs_no_pin(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        admin_user: User,
    ) -> None:
        sibling = Player.objects.create(group_id=device.group_id, nickname="Vega")
        GroupSettings(device.group_id).change({"math.add.up-to": "20"}, by=admin_user)
        GroupSettings(device.group_id, player=player).change(
            {"math.add.up-to": "100", "math.divide": "off"}, by=admin_user
        )
        GroupSettings(device.group_id, player=sibling).change(
            {"math.add.up-to": "10"}, by=admin_user
        )
        GroupSettings(device.group_id, "catch-the-answer", player).change(
            {"speed.add": "fast"}, by=admin_user
        )

        response = as_device(device).get(self.path_for(player.id))

        assert response.json() == {
            "settings": {"math.add.up-to": "100", "math.divide": "off"}
        }

    def test_another_groups_player_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        assert as_device(device).get(self.path_for(outsider.id)).status_code == 404

    def test_an_id_that_isnt_a_players_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        assert as_device(device).get(self.path_for(device.id)).status_code == 422

    def test_reading_needs_a_device_that_has_joined(
        self, lobby: Client, player: Player
    ) -> None:
        assert lobby.get(self.path_for(player.id)).status_code == 401
