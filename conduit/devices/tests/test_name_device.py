from collections.abc import Callable

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group


@pytest.mark.django_db
class TestNameDevice:
    @pytest.fixture
    def device_id(self) -> str:
        return PrefixedId.generate(IdPrefix.DEVICE)

    @pytest.fixture
    def another_groups_device(self) -> Device:
        return Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=Group.objects.create()
        )

    @staticmethod
    def path_for(device_id: str) -> str:
        return f"/api/v1/devices/{device_id}"

    @staticmethod
    def name(browser: Client, device_id: str, body: object) -> object:
        return browser.patch(
            TestNameDevice.path_for(device_id),
            data=body,
            content_type="application/json",
        )

    def test_naming_returns_the_device_with_its_new_name(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.name(as_device(device), device.id, {"name": " kitchen laptop "})

        assert response.status_code == 200
        assert response.json()["id"] == device.id
        assert response.json()["name"] == "kitchen laptop"
        assert set(response.json()) == {"id", "name", "lastSeenAt"}
        device.refresh_from_db()
        assert device.name == "kitchen laptop"

    def test_a_device_can_name_another_device_in_its_group(
        self, as_device: Callable[[Device], Client], device: Device, group: Group
    ) -> None:
        laptop = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )

        response = self.name(as_device(device), laptop.id, {"name": "kitchen laptop"})

        assert response.status_code == 200
        laptop.refresh_from_db()
        assert laptop.name == "kitchen laptop"

    def test_naming_another_groups_device_is_404(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        another_groups_device: Device,
    ) -> None:
        response = self.name(
            as_device(device), another_groups_device.id, {"name": "mine now"}
        )

        assert response.status_code == 404
        another_groups_device.refresh_from_db()
        assert another_groups_device.name == ""

    def test_naming_a_device_that_doesnt_exist_is_404(
        self, as_device: Callable[[Device], Client], device: Device, device_id: str
    ) -> None:
        response = self.name(as_device(device), device_id, {"name": "kitchen laptop"})

        assert response.status_code == 404
        assert "error" in response.json()

    @pytest.mark.parametrize(
        ("body", "sentence"),
        [
            ({}, "name is missing"),
            ({"name": None}, "name must be text"),
            ({"name": 5}, "name must be text"),
            ({"name": "   "}, "name must be 1 to 40 characters"),
            ({"name": "k" * 41}, "name must be 1 to 40 characters"),
        ],
    )
    def test_a_name_that_doesnt_match_is_422_and_says_why(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        body: dict[str, object],
        sentence: str,
    ) -> None:
        response = self.name(as_device(device), device.id, body)

        assert response.status_code == 422
        assert response.json() == {"error": sentence}

    def test_naming_with_a_body_that_isnt_json_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.name(as_device(device), device.id, "{not json")

        assert response.status_code == 422
        assert response.json() == {"error": "The request body isn't JSON"}

    def test_naming_ignores_a_field_the_contract_doesnt_list(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.name(
            as_device(device), device.id, {"name": "kitchen laptop", "id": "dev_other"}
        )

        assert response.status_code == 200
        assert response.json()["id"] == device.id

    def test_naming_needs_a_device_that_has_joined(
        self, lobby: Client, device: Device
    ) -> None:
        response = self.name(lobby, device.id, {"name": "kitchen laptop"})

        assert response.status_code == 401

    def test_naming_from_another_site_is_403(
        self, client: Client, device: Device
    ) -> None:
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = self.name(client, device.id, {"name": "kitchen laptop"})

        assert response.status_code == 403
