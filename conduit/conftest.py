from collections.abc import Callable

import pytest
from django.conf import settings
from django.test import Client
from django.utils import timezone

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.runs.models import Run
from conduit.users.models import User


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
def session(device: Device, player: Player) -> Session:
    return Session.objects.create(
        id=PrefixedId.generate(IdPrefix.SESSION),
        device=device,
        player=player,
        started_at=timezone.now(),
    )


@pytest.fixture
def run(session: Session) -> Run:
    return Run.objects.create(
        id=PrefixedId.generate(IdPrefix.RUN),
        session=session,
        game="tic-tac-toe",
        version="v1.0.1",
        started_at=timezone.now(),
    )


@pytest.fixture
def admin_user(db: None) -> User:
    return User.objects.create_superuser(
        "first-admin", password="a-long-made-up-phrase"
    )


@pytest.fixture
def signed_in(client: Client, admin_user: User) -> Client:
    client.force_login(admin_user)
    return client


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
