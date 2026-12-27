from collections.abc import Callable

import pytest
from django.test import Client

from conduit.adjustments.models import Setting
from conduit.adjustments.services import GroupSettings, SettingsShape
from conduit.devices.models import Device
from conduit.users.models import User, WrongPin
from conduit.users.services import PinHolders, PinLock, PinShape, UserPin


@pytest.mark.django_db
class TestChangeSettings:
    PATH = "/api/v1/settings"
    PIN = "4071"

    @pytest.fixture
    def admin_with_pin(self, admin_user: User) -> User:
        UserPin(admin_user).set(self.PIN)
        admin_user.save()
        return admin_user

    @classmethod
    def change(cls, browser: Client, body: object) -> object:
        return browser.patch(cls.PATH, data=body, content_type="application/json")

    def test_a_change_with_an_admins_pin_is_200_and_everything_in_force(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        browser = as_device(device)
        self.change(browser, {"pin": self.PIN, "settings": {"points.first-try": 3}})

        response = self.change(
            browser,
            {"pin": self.PIN, "settings": {"points.win": 10, "cost.head.crown": 80}},
        )

        assert response.status_code == 200
        assert response.json() == {
            "settings": {"points.first-try": 3, "points.win": 10, "cost.head.crown": 80}
        }
        assert browser.get(self.PATH).json() == response.json()

    def test_null_puts_a_setting_back(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        browser = as_device(device)
        self.change(browser, {"pin": self.PIN, "settings": {"points.win": 10}})

        response = self.change(
            browser, {"pin": self.PIN, "settings": {"points.win": None}}
        )

        assert response.json() == {"settings": {}}

    def test_the_change_is_kept_under_the_admin_whose_pin_it_was(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        self.change(
            as_device(device), {"pin": self.PIN, "settings": {"points.win": 10}}
        )

        kept = Setting.objects.get()
        assert (kept.key, kept.value, kept.game) == ("points.win", 10, "")
        assert kept.changed_by == admin_with_pin
        assert kept.group_id == device.group_id

    def test_a_pin_that_is_nobodys_is_403_and_changes_nothing(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        response = self.change(
            as_device(device), {"pin": "0000", "settings": {"points.win": 10}}
        )

        assert response.status_code == 403
        assert response.json() == {"error": PinHolders.NOT_AN_ADMINS}
        assert not Setting.objects.exists()
        assert WrongPin.objects.count() == 1

    def test_after_five_wrong_pins_even_the_right_one_is_429(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        browser = as_device(device)
        for _ in range(PinLock.WRONG_PINS):
            self.change(browser, {"pin": "0000", "settings": {}})

        response = self.change(
            browser, {"pin": self.PIN, "settings": {"points.win": 10}}
        )

        assert response.status_code == 429
        assert int(response["Retry-After"]) > 0
        assert not Setting.objects.exists()

    @pytest.mark.parametrize(
        ("body", "sentence"),
        [
            ({"settings": {"points.win": 10}}, "pin is missing"),
            ({"pin": "4071"}, "settings is missing"),
            ({"pin": "four", "settings": {}}, PinShape.NOT_A_PIN),
            ({"pin": "4071", "settings": []}, SettingsShape.NOT_AN_OBJECT),
            (
                {"pin": "4071", "settings": {"Points Win": 10}},
                SettingsShape.NOT_A_KEY.format(key="Points Win"),
            ),
            (
                {"pin": "4071", "settings": {"points.win": 10, "speed": True}},
                SettingsShape.NOT_A_VALUE.format(key="speed"),
            ),
        ],
    )
    def test_a_body_that_doesnt_match_is_422_says_why_and_changes_nothing(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
        body: dict[str, object],
        sentence: str,
    ) -> None:
        response = self.change(as_device(device), body)

        assert response.status_code == 422
        assert response.json() == {"error": sentence}
        assert not Setting.objects.exists()
        assert not WrongPin.objects.exists()

    def test_more_than_a_hundred_settings_is_413(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        too_many = {f"key-{n}": n for n in range(GroupSettings.MOST_AT_ONCE + 1)}

        response = self.change(
            as_device(device), {"pin": self.PIN, "settings": too_many}
        )

        assert response.status_code == 413
        assert response.json() == {"error": GroupSettings.TOO_MANY}

    def test_changing_needs_a_device_that_has_joined(
        self, lobby: Client, admin_with_pin: User
    ) -> None:
        response = self.change(lobby, {"pin": self.PIN, "settings": {}})

        assert response.status_code == 401

    def test_a_change_from_another_site_is_refused(
        self, client: Client, admin_with_pin: User
    ) -> None:
        response = self.change(client, {"pin": self.PIN, "settings": {}})

        assert response.status_code == 403
        assert not WrongPin.objects.exists()
