import pytest

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.groups.models import Device, Group, Player


@pytest.fixture
def group(db: None) -> Group:
    return Group.objects.create()


@pytest.fixture
def player(group: Group) -> Player:
    return Player.objects.create(group=group, nickname="Comet")


@pytest.fixture
def device(group: Group) -> Device:
    return Device.objects.create(id=PrefixedId.generate(IdPrefix.DEVICE), group=group)
