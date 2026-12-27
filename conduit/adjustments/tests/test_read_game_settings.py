from collections.abc import Callable

import pytest
from django.test import Client

from conduit.adjustments.services import GroupSettings
from conduit.core.slugs import GameSlug
from conduit.devices.models import Device
from conduit.users.models import User


@pytest.mark.django_db
class TestReadGameSettings:
    @staticmethod
    def path_for(game: str) -> str:
        return f"/api/v1/games/{game}/settings"

    def test_a_game_nobody_has_adjusted_has_none(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = as_device(device).get(self.path_for("catch-the-answer"))

        assert response.status_code == 200
        assert response.json() == {"settings": {}}

    def test_lists_that_games_and_no_other(
        self, as_device: Callable[[Device], Client], device: Device, admin_user: User
    ) -> None:
        GroupSettings(device.group_id, "catch-the-answer").change(
            {"speed.divide": "fast", "questions": 12}, by=admin_user
        )
        GroupSettings(device.group_id, "keepy-uppy").change(
            {"speed": "slow"}, by=admin_user
        )
        GroupSettings(device.group_id).change({"points.win": 10}, by=admin_user)

        response = as_device(device).get(self.path_for("catch-the-answer"))

        assert response.json() == {
            "settings": {"speed.divide": "fast", "questions": 12}
        }

    def test_a_game_that_isnt_a_games_name_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = as_device(device).get(self.path_for("Tic%20Tac%20Toe"))

        assert response.status_code == 422
        assert response.json() == {"error": GameSlug.NOT_A_SLUG}

    def test_reading_needs_a_device_that_has_joined(self, lobby: Client) -> None:
        assert lobby.get(self.path_for("catch-the-answer")).status_code == 401
