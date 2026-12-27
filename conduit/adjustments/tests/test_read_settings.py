from collections.abc import Callable

import pytest
from django.test import Client

from conduit.adjustments.services import GroupSettings
from conduit.devices.models import Device
from conduit.users.models import User


@pytest.mark.django_db
class TestReadSettings:
    PATH = "/api/v1/settings"

    def test_is_empty_until_an_admin_changes_something(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = as_device(device).get(self.PATH)

        assert response.status_code == 200
        assert response.json() == {"settings": {}}

    def test_lists_what_is_in_force_and_needs_no_pin(
        self, as_device: Callable[[Device], Client], device: Device, admin_user: User
    ) -> None:
        settings = GroupSettings(device.group_id)
        settings.change({"points.win": 10, "cost.head.crown": 80}, by=admin_user)
        settings.change({"points.win": None, "speed": "fast"}, by=admin_user)

        response = as_device(device).get(self.PATH)

        assert response.json() == {"settings": {"cost.head.crown": 80, "speed": "fast"}}

    def test_leaves_out_a_games_settings(
        self, as_device: Callable[[Device], Client], device: Device, admin_user: User
    ) -> None:
        GroupSettings(device.group_id, "catch-the-answer").change(
            {"speed": "fast"}, by=admin_user
        )

        response = as_device(device).get(self.PATH)

        assert response.json() == {"settings": {}}

    def test_reading_needs_a_device_that_has_joined(self, lobby: Client) -> None:
        assert lobby.get(self.PATH).status_code == 401
