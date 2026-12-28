from collections.abc import Callable

import pytest
from django.test import Client

from conduit.adjustments.services import GroupSettings
from conduit.core.slugs import GameSlug
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.users.models import User


@pytest.mark.django_db
class TestReadPlayerGameSettings:
    @staticmethod
    def path_for(player_id: str, game: str = "catch-the-answer") -> str:
        return f"/api/v1/players/{player_id}/games/{game}/settings"

    def test_a_game_nobody_has_adjusted_for_that_player_has_none(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).get(self.path_for(player.id))

        assert response.status_code == 200
        assert response.json() == {"settings": {}}

    def test_lists_that_games_settings_for_that_player_and_no_other(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        admin_user: User,
    ) -> None:
        GroupSettings(device.group_id, "catch-the-answer", player).change(
            {"speed.divide": "fast"}, by=admin_user
        )
        GroupSettings(device.group_id, "catch-the-answer").change(
            {"speed.divide": "slow", "speed.add": "slow"}, by=admin_user
        )
        GroupSettings(device.group_id, "keepy-uppy", player).change(
            {"speed": "slow"}, by=admin_user
        )
        GroupSettings(device.group_id, player=player).change(
            {"math.divide": "off"}, by=admin_user
        )

        response = as_device(device).get(self.path_for(player.id))

        assert response.json() == {"settings": {"speed.divide": "fast"}}

    def test_a_game_that_isnt_a_games_name_is_422(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).get(self.path_for(player.id, "Tic%20Tac%20Toe"))

        assert response.status_code == 422
        assert response.json() == {"error": GameSlug.NOT_A_SLUG}

    def test_another_groups_player_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        assert as_device(device).get(self.path_for(outsider.id)).status_code == 404

    def test_reading_needs_a_device_that_has_joined(
        self, lobby: Client, player: Player
    ) -> None:
        assert lobby.get(self.path_for(player.id)).status_code == 401
