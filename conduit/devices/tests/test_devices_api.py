import re
from collections.abc import Callable

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.errors import ErrorResponse
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.play.services import Profile


@pytest.mark.django_db
class TestDevicesApi:
    LIST = "/api/v1/devices"
    CONTRACT_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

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
            TestDevicesApi.path_for(device_id),
            data=body,
            content_type="application/json",
        )

    def test_joining_is_204_with_no_body(self, lobby: Client, device_id: str) -> None:
        response = lobby.put(self.path_for(device_id))

        assert response.status_code == 204
        assert response.content == b""
        assert Device.objects.get().id == device_id

    def test_joining_hands_the_device_its_cookie(
        self, lobby: Client, device_id: str
    ) -> None:
        response = lobby.put(self.path_for(device_id))

        cookie = response.cookies[settings.DEVICE_COOKIE_NAME]
        assert DeviceCookie(cookie.value).device_id == device_id
        assert cookie["httponly"]
        assert cookie["secure"]
        assert cookie["samesite"] == "Strict"
        assert cookie["path"] == "/api/"
        assert cookie["max-age"] == 30 * 24 * 60 * 60

    def test_the_cookie_is_what_the_other_calls_know_the_device_by(
        self, lobby: Client, device_id: str
    ) -> None:
        lobby.put(self.path_for(device_id))

        response = lobby.get("/api/v1/profile")

        assert response.status_code == 401
        assert response.json() == {"error": Profile.NOBODY_PLAYING}

    def test_every_device_joins_the_same_group(
        self, lobby: Client, device_id: str
    ) -> None:
        lobby.put(self.path_for(device_id))
        lobby.put(self.path_for(PrefixedId.generate(IdPrefix.DEVICE)))

        assert Device.objects.count() == 2
        assert Group.objects.count() == 1

    def test_joining_again_hands_the_cookie_back(
        self, lobby: Client, device_id: str
    ) -> None:
        lobby.put(self.path_for(device_id))
        lobby.cookies.clear()

        response = lobby.put(self.path_for(device_id))

        assert response.status_code == 204
        assert settings.DEVICE_COOKIE_NAME in response.cookies
        assert Device.objects.count() == 1

    def test_a_browser_can_join_as_a_different_device(
        self, lobby: Client, device_id: str
    ) -> None:
        another_device_id = PrefixedId.generate(IdPrefix.DEVICE)
        lobby.put(self.path_for(device_id))

        response = lobby.put(self.path_for(another_device_id))

        cookie = response.cookies[settings.DEVICE_COOKIE_NAME]
        assert DeviceCookie(cookie.value).device_id == another_device_id

    def test_a_body_is_ignored(self, lobby: Client, device_id: str) -> None:
        response = lobby.put(
            self.path_for(device_id),
            data={"name": "kitchen laptop"},
            content_type="application/json",
        )

        assert response.status_code == 204
        assert Device.objects.get().name == ""

    @pytest.mark.parametrize(
        "not_a_device_id", ["kitchen-laptop", PrefixedId.generate(IdPrefix.PLAYER)]
    )
    def test_an_id_that_isnt_a_device_id_is_422(
        self, lobby: Client, not_a_device_id: str
    ) -> None:
        response = lobby.put(self.path_for(not_a_device_id))

        assert response.status_code == 422
        assert response.json() == {"error": f"“{not_a_device_id}” is not a device id"}
        assert settings.DEVICE_COOKIE_NAME not in response.cookies

    def test_joining_from_another_site_is_403(
        self, client: Client, device_id: str
    ) -> None:
        response = client.put(self.path_for(device_id))

        assert response.status_code == 403
        assert response.json() == {"error": ErrorResponse.default_message(403)}
        assert not Device.objects.exists()

    def test_listing_returns_the_groups_devices_in_the_order_they_joined(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        group: Group,
        another_groups_device: Device,
    ) -> None:
        laptop = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group, name="kitchen laptop"
        )

        response = as_device(device).get(self.LIST)

        assert response.status_code == 200
        listed = response.json()["devices"]
        assert [(each["id"], each["name"]) for each in listed] == [
            (device.id, None),
            (laptop.id, "kitchen laptop"),
        ]

    def test_listing_gives_each_device_exactly_the_contracts_fields(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = as_device(device).get(self.LIST)

        assert list(response.json()) == ["devices"]
        (listed,) = response.json()["devices"]
        assert set(listed) == {"id", "name", "lastSeenAt"}
        assert self.CONTRACT_TIME.match(listed["lastSeenAt"])

    def test_listing_needs_a_device_that_has_joined(self, client: Client) -> None:
        response = client.get(self.LIST)

        assert response.status_code == 401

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
