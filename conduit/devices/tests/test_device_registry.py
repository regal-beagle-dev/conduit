from datetime import timedelta

import pytest
from django.utils import timezone

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.models import Device
from conduit.devices.services import DeviceRegistry
from conduit.groups.models import Group


@pytest.mark.django_db
class TestDeviceRegistry:
    @pytest.fixture
    def device_id(self) -> str:
        return PrefixedId.generate(IdPrefix.DEVICE)

    def test_the_first_device_to_join_makes_the_group(self, device_id: str) -> None:
        device = DeviceRegistry().join(device_id)

        assert device.id == device_id
        assert list(Group.objects.all()) == [device.group]

    def test_every_later_device_joins_the_same_group(self, device_id: str) -> None:
        first = DeviceRegistry().join(device_id)

        second = DeviceRegistry().join(PrefixedId.generate(IdPrefix.DEVICE))

        assert second.group == first.group
        assert Group.objects.count() == 1

    def test_joining_again_changes_nothing_but_when_it_was_seen(
        self, device_id: str
    ) -> None:
        first_time = DeviceRegistry().join(device_id)
        long_ago = timezone.now() - timedelta(days=30)
        Device.objects.filter(pk=device_id).update(last_seen_at=long_ago)

        second_time = DeviceRegistry().join(device_id)

        assert second_time == first_time
        assert Device.objects.count() == 1
        assert timezone.now() - second_time.last_seen_at < timedelta(seconds=5)

    @pytest.mark.parametrize(
        "not_a_device_id", ["kitchen-laptop", PrefixedId.generate(IdPrefix.PLAYER)]
    )
    def test_refuses_an_id_that_isnt_a_device_id(self, not_a_device_id: str) -> None:
        with pytest.raises(InvalidId):
            DeviceRegistry().join(not_a_device_id)

        assert not Device.objects.exists()
        assert not Group.objects.exists()

    def test_a_device_in_another_group_is_no_such_thing(self, device_id: str) -> None:
        Group.objects.create()
        another_group = Group.objects.create()
        Device.objects.create(id=device_id, group=another_group)

        with pytest.raises(ApiError) as refusal:
            DeviceRegistry().join(device_id)

        assert refusal.value.status == 404
