import pytest
from django.conf import settings
from django.core import signing
from django.http import HttpResponse
from django.test import RequestFactory
from pytest_django import Settings

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.cookies import DeviceCookie


class TestDeviceCookie:
    @pytest.fixture
    def device_id(self) -> str:
        return PrefixedId.generate(IdPrefix.DEVICE)

    @staticmethod
    def signed_at(device_id: str, seconds_ago: float) -> DeviceCookie:
        now = signing.time.time()
        with pytest.MonkeyPatch.context() as the_past:
            the_past.setattr(signing.time, "time", lambda: now - seconds_ago)
            return DeviceCookie.for_device(device_id)

    def test_reads_back_the_device_it_was_made_for(self, device_id: str) -> None:
        cookie = DeviceCookie.for_device(device_id)

        assert DeviceCookie(cookie.value).device_id == device_id

    def test_holds_the_device_and_nothing_about_who_is_playing(
        self, device_id: str
    ) -> None:
        assert DeviceCookie.for_device(device_id).value.split(":")[0] == device_id

    def test_is_read_from_the_request_by_its_configured_name(
        self, rf: RequestFactory, device_id: str
    ) -> None:
        request = rf.get("/api/v1/profile")
        request.COOKIES[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device_id
        ).value

        assert DeviceCookie.from_request(request).device_id == device_id

    def test_is_set_the_way_the_contract_says(self, device_id: str) -> None:
        response = HttpResponse()

        DeviceCookie.for_device(device_id).set_on(response)

        cookie = response.cookies[settings.DEVICE_COOKIE_NAME]
        assert DeviceCookie(cookie.value).device_id == device_id
        assert cookie["httponly"]
        assert cookie["secure"]
        assert cookie["samesite"] == "Strict"

    def test_is_sent_only_to_the_api_and_kept_for_its_configured_lifetime(
        self, device_id: str
    ) -> None:
        response = HttpResponse()

        DeviceCookie.for_device(device_id).set_on(response)

        cookie = response.cookies[settings.DEVICE_COOKIE_NAME]
        assert cookie["path"] == "/api/"
        assert cookie["max-age"] == settings.DEVICE_COOKIE_MAX_AGE.total_seconds()
        assert cookie["domain"] == ""

    def test_names_no_device_when_the_request_has_no_cookie(
        self, rf: RequestFactory
    ) -> None:
        assert DeviceCookie.from_request(rf.get("/api/v1/profile")).device_id is None

    @pytest.mark.parametrize("empty", [None, ""])
    def test_names_no_device_when_empty(self, empty: str | None) -> None:
        assert DeviceCookie(empty).device_id is None

    def test_refuses_a_bare_device_id(self, device_id: str) -> None:
        assert DeviceCookie(device_id).device_id is None

    def test_refuses_a_value_changed_after_signing(self, device_id: str) -> None:
        value = DeviceCookie.for_device(device_id).value
        another_device = PrefixedId.generate(IdPrefix.DEVICE)
        last_character_changed = value[:-1] + ("A" if value[-1] != "A" else "B")

        assert DeviceCookie(value.replace(device_id, another_device)).device_id is None
        assert DeviceCookie(last_character_changed).device_id is None

    def test_refuses_a_value_signed_with_another_key(
        self, device_id: str, settings: Settings
    ) -> None:
        value = DeviceCookie.for_device(device_id).value
        settings.SECRET_KEY = "a-different-key"

        assert DeviceCookie(value).device_id is None

    def test_refuses_something_else_the_api_signed(self, device_id: str) -> None:
        signed_elsewhere = signing.TimestampSigner(salt="something.else").sign(
            device_id
        )

        assert DeviceCookie(signed_elsewhere).device_id is None

    @pytest.mark.parametrize(
        "not_a_device_id", [PrefixedId.generate(IdPrefix.PLAYER), "kitchen-laptop"]
    )
    def test_refuses_a_signed_value_that_isnt_a_device_id(
        self, not_a_device_id: str
    ) -> None:
        signed = signing.TimestampSigner(salt=DeviceCookie.SALT).sign(not_a_device_id)

        assert DeviceCookie(signed).device_id is None

    def test_refuses_a_value_older_than_its_lifetime(self, device_id: str) -> None:
        lifetime = settings.DEVICE_COOKIE_MAX_AGE.total_seconds()

        too_old = self.signed_at(device_id, seconds_ago=lifetime + 60)
        still_good = self.signed_at(device_id, seconds_ago=lifetime - 60)

        assert DeviceCookie(too_old.value).device_id is None
        assert DeviceCookie(still_good.value).device_id == device_id
