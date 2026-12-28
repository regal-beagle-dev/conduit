from collections.abc import Callable

import pytest
from django.test import Client

from conduit.adjustments.models import Setting
from conduit.devices.models import Device
from conduit.players.models import Player
from conduit.users.models import User
from conduit.users.services import PinHolders, UserPin


@pytest.mark.django_db
class TestChangePlayerGameSettings:
    PIN = "4071"

    @pytest.fixture
    def admin_with_pin(self, admin_user: User) -> User:
        UserPin(admin_user).set(self.PIN)
        admin_user.save()
        return admin_user

    @staticmethod
    def path_for(player_id: str, game: str = "catch-the-answer") -> str:
        return f"/api/v1/players/{player_id}/games/{game}/settings"

    @classmethod
    def change(cls, browser: Client, player_id: str, body: object) -> object:
        return browser.patch(
            cls.path_for(player_id), data=body, content_type="application/json"
        )

    def test_a_change_is_200_and_that_games_settings_for_that_player(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        admin_with_pin: User,
    ) -> None:
        browser = as_device(device)

        response = self.change(
            browser,
            player.id,
            {"pin": self.PIN, "settings": {"speed.divide": "fast"}},
        )

        assert response.status_code == 200
        assert response.json() == {"settings": {"speed.divide": "fast"}}
        assert browser.get(self.path_for(player.id)).json() == response.json()
        everyones = browser.get("/api/v1/games/catch-the-answer/settings").json()
        assert everyones == {"settings": {}}
        kept = Setting.objects.get()
        assert (kept.player, kept.game) == (player, "catch-the-answer")
        assert kept.changed_by == admin_with_pin

    def test_a_pin_that_is_nobodys_is_403_and_changes_nothing(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        admin_with_pin: User,
    ) -> None:
        response = self.change(
            as_device(device),
            player.id,
            {"pin": "0000", "settings": {"speed.divide": "fast"}},
        )

        assert response.status_code == 403
        assert response.json() == {"error": PinHolders.NOT_AN_ADMINS}
        assert not Setting.objects.exists()

    def test_changing_needs_a_device_that_has_joined(
        self, lobby: Client, player: Player, admin_with_pin: User
    ) -> None:
        response = self.change(lobby, player.id, {"pin": self.PIN, "settings": {}})

        assert response.status_code == 401

    def test_a_change_from_another_site_is_refused(
        self, client: Client, player: Player, admin_with_pin: User
    ) -> None:
        response = self.change(client, player.id, {"pin": self.PIN, "settings": {}})

        assert response.status_code == 403
