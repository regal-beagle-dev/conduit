from collections.abc import Callable

import pytest
from django.test import Client

from conduit.adjustments.models import Setting
from conduit.adjustments.services import GroupSettings
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.users.models import User, WrongPin
from conduit.users.services import PinHolders, UserPin


@pytest.mark.django_db
class TestChangePlayerSettings:
    PIN = "4071"

    @pytest.fixture
    def admin_with_pin(self, admin_user: User) -> User:
        UserPin(admin_user).set(self.PIN)
        admin_user.save()
        return admin_user

    @staticmethod
    def path_for(player_id: str) -> str:
        return f"/api/v1/players/{player_id}/settings"

    @classmethod
    def change(cls, browser: Client, player_id: str, body: object) -> object:
        return browser.patch(
            cls.path_for(player_id), data=body, content_type="application/json"
        )

    def test_a_change_is_200_and_that_players_settings_and_everyones_stay(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        admin_with_pin: User,
    ) -> None:
        GroupSettings(device.group_id).change({"math.add.up-to": "20"}, admin_with_pin)
        browser = as_device(device)

        response = self.change(
            browser,
            player.id,
            {"pin": self.PIN, "settings": {"math.add.up-to": "100"}},
        )

        assert response.status_code == 200
        assert response.json() == {"settings": {"math.add.up-to": "100"}}
        assert browser.get(self.path_for(player.id)).json() == response.json()
        assert browser.get("/api/v1/settings").json() == {
            "settings": {"math.add.up-to": "20"}
        }

    def test_the_change_is_kept_under_the_player_and_the_admin(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        admin_with_pin: User,
    ) -> None:
        self.change(
            as_device(device),
            player.id,
            {"pin": self.PIN, "settings": {"math.divide": "off"}},
        )

        kept = Setting.objects.get()
        assert (kept.player, kept.game, kept.key, kept.value) == (
            player,
            "",
            "math.divide",
            "off",
        )
        assert kept.changed_by == admin_with_pin

    def test_null_puts_the_players_setting_back(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        admin_with_pin: User,
    ) -> None:
        browser = as_device(device)
        self.change(
            browser, player.id, {"pin": self.PIN, "settings": {"math.divide": "off"}}
        )

        response = self.change(
            browser, player.id, {"pin": self.PIN, "settings": {"math.divide": None}}
        )

        assert response.json() == {"settings": {}}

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
            {"pin": "0000", "settings": {"math.divide": "off"}},
        )

        assert response.status_code == 403
        assert response.json() == {"error": PinHolders.NOT_AN_ADMINS}
        assert not Setting.objects.exists()

    def test_another_groups_player_is_404_and_isnt_a_wrong_guess(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        response = self.change(
            as_device(device),
            outsider.id,
            {"pin": "0000", "settings": {"math.divide": "off"}},
        )

        assert response.status_code == 404
        assert not WrongPin.objects.exists()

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
