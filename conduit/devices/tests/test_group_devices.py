import pytest

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.models import Device
from conduit.devices.services import GroupDevices
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestGroupDevices:
    @pytest.fixture
    def another_groups_device(self) -> Device:
        return Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=Group.objects.create()
        )

    def test_lists_the_groups_devices_in_the_order_they_joined(
        self, group: Group, another_groups_device: Device
    ) -> None:
        joined = [
            Device.objects.create(id=PrefixedId.generate(IdPrefix.DEVICE), group=group)
            for _ in range(3)
        ]

        assert list(GroupDevices(group.id).all()) == joined

    def test_finds_a_device_in_the_group(self, group: Group, device: Device) -> None:
        assert GroupDevices(group.id).find(device.id) == device

    def test_another_groups_device_is_no_such_thing(
        self, group: Group, another_groups_device: Device
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            GroupDevices(group.id).find(another_groups_device.id)

        assert refusal.value.status == 404
        assert "No such device" in refusal.value.message

    def test_refuses_an_id_that_isnt_a_device_id(
        self, group: Group, player: Player
    ) -> None:
        with pytest.raises(InvalidId):
            GroupDevices(group.id).find(player.id)
