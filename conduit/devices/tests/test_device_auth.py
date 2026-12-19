from collections.abc import Callable
from datetime import timedelta

import pytest
from django.conf import settings
from django.http import HttpRequest
from django.test import RequestFactory
from django.utils import timezone
from pytest_django import DjangoAssertNumQueries

from conduit.core.errors import ApiError
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.auth import DeviceAuth
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.players.models import Player


@pytest.mark.django_db
class TestDeviceAuth:
    FORGERIES: tuple[Callable[[Device], str], ...] = (
        lambda device: "",
        lambda device: "nonsense",
        lambda device: device.id,
        lambda device: f"{device.id}:1abcde:forged",
        lambda device: DeviceCookie.for_device(device.id).value[:-1],
    )

    @pytest.fixture
    def request_with_cookie(self, rf: RequestFactory) -> Callable[[str], HttpRequest]:
        def build(cookie: str) -> HttpRequest:
            request = rf.get("/api/v1/profile")
            request.COOKIES[settings.DEVICE_COOKIE_NAME] = cookie
            return request

        return build

    @staticmethod
    def assert_refused(request: HttpRequest) -> None:
        with pytest.raises(ApiError) as refusal:
            DeviceAuth()(request)

        assert refusal.value.status == 401
        assert refusal.value.message == DeviceAuth.NOT_JOINED

    def test_finds_the_device_the_cookie_was_made_for(
        self, device: Device, request_with_cookie: Callable[[str], HttpRequest]
    ) -> None:
        request = request_with_cookie(DeviceCookie.for_device(device.id).value)

        assert DeviceAuth()(request) == device

    def test_loads_who_is_playing_along_with_the_device(
        self,
        device: Device,
        player: Player,
        request_with_cookie: Callable[[str], HttpRequest],
        django_assert_num_queries: DjangoAssertNumQueries,
    ) -> None:
        device.current_player = player
        device.save()
        request = request_with_cookie(DeviceCookie.for_device(device.id).value)

        with django_assert_num_queries(2):
            assert DeviceAuth()(request).current_player == player

    def test_marks_the_device_as_seen(
        self, device: Device, request_with_cookie: Callable[[str], HttpRequest]
    ) -> None:
        long_ago = timezone.now() - timedelta(days=30)
        Device.objects.filter(pk=device.pk).update(last_seen_at=long_ago)

        DeviceAuth()(request_with_cookie(DeviceCookie.for_device(device.id).value))

        device.refresh_from_db()
        assert timezone.now() - device.last_seen_at < timedelta(seconds=5)

    def test_refuses_a_request_with_no_cookie(self, rf: RequestFactory) -> None:
        self.assert_refused(rf.get("/api/v1/profile"))

    @pytest.mark.parametrize(
        "forge",
        FORGERIES,
        ids=["empty", "nonsense", "bare id", "made-up signature", "cut short"],
    )
    def test_refuses_a_cookie_the_api_didnt_sign(
        self,
        device: Device,
        request_with_cookie: Callable[[str], HttpRequest],
        forge: Callable[[Device], str],
    ) -> None:
        self.assert_refused(request_with_cookie(forge(device)))

    def test_refuses_a_device_the_api_doesnt_know(
        self, request_with_cookie: Callable[[str], HttpRequest]
    ) -> None:
        unknown_device_id = PrefixedId.generate(IdPrefix.DEVICE)

        self.assert_refused(
            request_with_cookie(DeviceCookie.for_device(unknown_device_id).value)
        )
