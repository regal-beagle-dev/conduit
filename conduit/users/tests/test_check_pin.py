from collections.abc import Callable

import pytest
from django.test import Client

from conduit.devices.models import Device
from conduit.users.models import User, WrongPin
from conduit.users.services import PinHolders, PinLock, PinShape, UserPin


@pytest.mark.django_db
class TestCheckPin:
    PATH = "/api/v1/pin"

    @pytest.fixture
    def admin_with_pin(self, admin_user: User) -> User:
        UserPin(admin_user).set("4071")
        admin_user.save()
        return admin_user

    @classmethod
    def check(cls, browser: Client, body: object) -> object:
        return browser.post(cls.PATH, data=body, content_type="application/json")

    def test_an_admins_pin_is_200_and_their_name(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        response = self.check(as_device(device), {"pin": "4071"})

        assert response.status_code == 200
        assert response.json() == {"name": "first-admin"}

    def test_a_pin_that_is_nobodys_is_403(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        response = self.check(as_device(device), {"pin": "4072"})

        assert response.status_code == 403
        assert response.json() == {"error": PinHolders.NOT_AN_ADMINS}

    @pytest.mark.parametrize("body", [{}, {"pin": 4071}, {"pin": "four"}, {"pin": ""}])
    def test_a_pin_that_isnt_shaped_like_one_is_422_and_isnt_a_wrong_guess(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
        body: dict[str, object],
    ) -> None:
        response = self.check(as_device(device), body)

        assert response.status_code == 422
        expected = PinShape.NOT_A_PIN if "pin" in body else "pin is missing"
        assert response.json() == {"error": expected}
        assert not WrongPin.objects.exists()

    def test_the_sixth_guess_is_429_and_says_how_long_to_wait(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        admin_with_pin: User,
    ) -> None:
        browser = as_device(device)
        for _ in range(PinLock.WRONG_PINS):
            assert self.check(browser, {"pin": "0000"}).status_code == 403

        response = self.check(browser, {"pin": "4071"})

        assert response.status_code == 429
        assert response.json() == {"error": PinHolders.LOCKED}
        assert 590 <= int(response["Retry-After"]) <= 600

    def test_checking_needs_a_device_that_has_joined(
        self, lobby: Client, admin_with_pin: User
    ) -> None:
        response = self.check(lobby, {"pin": "4071"})

        assert response.status_code == 401

    def test_a_check_from_another_site_is_refused(
        self, client: Client, admin_with_pin: User
    ) -> None:
        response = self.check(client, {"pin": "4071"})

        assert response.status_code == 403
        assert not WrongPin.objects.exists()
