import re
from collections.abc import Callable

import pytest
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.models import Device
from conduit.groups.models import Group


@pytest.mark.django_db
class TestListDevices:
    LIST = "/api/v1/devices"
    CONTRACT_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    @pytest.fixture
    def another_groups_device(self) -> Device:
        return Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=Group.objects.create()
        )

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
