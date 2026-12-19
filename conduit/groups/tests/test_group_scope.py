import pytest

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.groups.models import Device, Group, Player
from conduit.groups.services import GroupScope


@pytest.mark.django_db
class TestGroupScope:
    @pytest.fixture
    def another_groups_device(self) -> Device:
        return Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=Group.objects.create()
        )

    @pytest.fixture
    def another_groups_player(self) -> Player:
        return Player.objects.create(group=Group.objects.create(), nickname="Vega")

    @staticmethod
    def assert_no_such_thing(refusal: pytest.ExceptionInfo[ApiError]) -> None:
        assert refusal.value.status == 404
        assert "belongs to another group" in refusal.value.message

    def test_lists_the_groups_devices_in_the_order_they_joined(
        self, group: Group, another_groups_device: Device
    ) -> None:
        joined = [
            Device.objects.create(id=PrefixedId.generate(IdPrefix.DEVICE), group=group)
            for _ in range(3)
        ]

        assert list(GroupScope(group.id).devices()) == joined

    def test_finds_a_device_in_the_group(self, group: Group, device: Device) -> None:
        assert GroupScope(group.id).device(device.id) == device

    def test_a_device_that_doesnt_exist_is_no_such_thing(self, group: Group) -> None:
        with pytest.raises(ApiError) as refusal:
            GroupScope(group.id).device(PrefixedId.generate(IdPrefix.DEVICE))

        self.assert_no_such_thing(refusal)

    def test_another_groups_device_is_no_such_thing(
        self, group: Group, another_groups_device: Device
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            GroupScope(group.id).device(another_groups_device.id)

        self.assert_no_such_thing(refusal)

    def test_refuses_an_id_that_isnt_a_device_id(self, group: Group) -> None:
        with pytest.raises(InvalidId):
            GroupScope(group.id).device("kitchen-laptop")

    def test_lists_the_groups_players_in_the_order_they_were_added(
        self, group: Group, another_groups_player: Player
    ) -> None:
        added = [
            Player.objects.create(group=group, nickname=nickname)
            for nickname in ("Zed", "Comet", "Nova")
        ]

        assert list(GroupScope(group.id).players()) == added

    def test_finds_a_player_in_the_group(self, group: Group, player: Player) -> None:
        assert GroupScope(group.id).player(player.id) == player

    def test_a_player_that_doesnt_exist_is_no_such_thing(self, group: Group) -> None:
        with pytest.raises(ApiError) as refusal:
            GroupScope(group.id).player(PrefixedId.generate(IdPrefix.PLAYER))

        self.assert_no_such_thing(refusal)

    def test_another_groups_player_is_no_such_thing(
        self, group: Group, another_groups_player: Player
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            GroupScope(group.id).player(another_groups_player.id)

        self.assert_no_such_thing(refusal)

    def test_refuses_an_id_that_isnt_a_player_id(
        self, group: Group, device: Device
    ) -> None:
        with pytest.raises(InvalidId):
            GroupScope(group.id).player(device.id)
