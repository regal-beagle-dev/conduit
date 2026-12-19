import pytest
from django.conf import settings
from django.test import Client

from conduit.core.errors import ErrorResponse
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.services import Profile
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group


@pytest.mark.django_db
class TestJoinDevice:
    @pytest.fixture
    def device_id(self) -> str:
        return PrefixedId.generate(IdPrefix.DEVICE)

    @staticmethod
    def path_for(device_id: str) -> str:
        return f"/api/v1/devices/{device_id}"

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
