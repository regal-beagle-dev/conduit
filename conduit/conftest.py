from collections.abc import Callable

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.fixture
def group(db: None) -> Group:
    return Group.objects.create()


@pytest.fixture
def player(group: Group) -> Player:
    return Player.objects.create(group=group, nickname="Comet")


@pytest.fixture
def device(group: Group) -> Device:
    return Device.objects.create(id=PrefixedId.generate(IdPrefix.DEVICE), group=group)


@pytest.fixture
def lobby() -> Client:
    return Client(headers={"origin": settings.ARCADE_ORIGIN})


@pytest.fixture
def as_device(lobby: Client) -> Callable[[Device], Client]:
    def send_cookie_of(device: Device) -> Client:
        cookie = DeviceCookie.for_device(device.id)
        lobby.cookies[settings.DEVICE_COOKIE_NAME] = cookie.value
        return lobby

    return send_cookie_of
