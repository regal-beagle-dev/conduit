from collections.abc import Callable

import pytest
from django.test import Client

from conduit.adjustments.models import Setting
from conduit.core.slugs import GameSlug
from conduit.devices.models import Device
from conduit.users.models import User, WrongPin
from conduit.users.services import PinHolders, UserPin


@pytest.mark.django_db
class TestChangeGameSettings:
    PIN = "4071"

    @pytest.fixture
    def admin_with_pin(self, admin_user: User) -> User:
        UserPin(admin_user).set(self.PIN)
        admin_user.save()
        return admin_user

    @staticmethod
    def path_for(game: str) -> str:
        return f"/api/v1/games/{game}/settings"

    @classmethod
    def change(cls, browser: Client, game: str, body: object) -> object:
        return browser.patch(
            cls.path_for(game), data=body, content_type="application/json"
        )

    def test_a_change_is_200_and_that_games_settings(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        browser = as_device(device)

        response = self.change(
            browser,
            "catch-the-answer",
            {"pin": self.PIN, "settings": {"speed.divide": "fast", "questions": 12}},
        )

        assert response.status_code == 200
        assert response.json() == {
            "settings": {"speed.divide": "fast", "questions": 12}
        }
        assert browser.get(self.path_for("catch-the-answer")).json() == response.json()
        assert browser.get("/api/v1/settings").json() == {"settings": {}}

    def test_the_change_is_kept_under_the_game_and_the_admin(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        self.change(
            as_device(device),
            "catch-the-answer",
            {"pin": self.PIN, "settings": {"speed.divide": "fast"}},
        )

        kept = Setting.objects.get()
        assert (kept.game, kept.key, kept.value) == (
            "catch-the-answer",
            "speed.divide",
            "fast",
        )
        assert kept.changed_by == admin_with_pin

    def test_a_pin_that_is_nobodys_is_403_and_changes_nothing(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        response = self.change(
            as_device(device),
            "catch-the-answer",
            {"pin": "0000", "settings": {"speed.divide": "fast"}},
        )

        assert response.status_code == 403
        assert response.json() == {"error": PinHolders.NOT_AN_ADMINS}
        assert not Setting.objects.exists()

    def test_a_game_that_isnt_a_games_name_is_422_and_isnt_a_wrong_guess(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        response = self.change(
            as_device(device),
            "Tic%20Tac%20Toe",
            {"pin": "0000", "settings": {"speed": "fast"}},
        )

        assert response.status_code == 422
        assert response.json() == {"error": GameSlug.NOT_A_SLUG}
        assert not WrongPin.objects.exists()

    def test_changing_needs_a_device_that_has_joined(
        self, lobby: Client, admin_with_pin: User
    ) -> None:
        response = self.change(
            lobby, "catch-the-answer", {"pin": self.PIN, "settings": {}}
        )

        assert response.status_code == 401

    def test_a_change_from_another_site_is_refused(
        self, client: Client, admin_with_pin: User
    ) -> None:
        response = self.change(
            client, "catch-the-answer", {"pin": self.PIN, "settings": {}}
        )

        assert response.status_code == 403
