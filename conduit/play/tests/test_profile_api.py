from collections.abc import Callable

import pytest
from django.conf import settings
from django.http import HttpRequest
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from conduit.core.errors import ErrorResponse
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.auth import DeviceAuth
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.play.models import Session
from conduit.play.services import Profile
from conduit.players.models import Player


@pytest.mark.django_db
class TestProfileApi:
    PATH = "/api/v1/profile"
    NOT_JOINED = {"error": DeviceAuth.NOT_JOINED}
    NOBODY_PLAYING = {"error": Profile.NOBODY_PLAYING}

    @staticmethod
    def start_playing(device: Device, player: Player) -> None:
        device.current_player = player
        device.save()

    @staticmethod
    def new_session_id() -> str:
        return PrefixedId.generate(IdPrefix.SESSION)

    @staticmethod
    def pick(browser: Client, player_id: str, session_id: str) -> object:
        return browser.put(
            TestProfileApi.PATH,
            data={"id": player_id, "session": session_id},
            content_type="application/json",
        )

    def test_returns_the_player_in_the_contracts_shape(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        self.start_playing(device, player)

        response = as_device(device).get(self.PATH)

        assert response.status_code == 200
        assert response["Content-Type"].startswith("application/json")
        assert response.json() == {"id": player.id, "nickname": "Comet", "avatar": {}}

    def test_returns_whatever_avatar_is_stored(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        player.avatar = {"hat": "wizard"}
        player.save()
        self.start_playing(device, player)

        assert as_device(device).get(self.PATH).json()["avatar"] == {"hat": "wizard"}

    def test_is_401_when_nobody_is_playing(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = as_device(device).get(self.PATH)

        assert response.status_code == 401
        assert response.json() == self.NOBODY_PLAYING

    def test_is_401_for_a_device_that_hasnt_joined(self, client: Client) -> None:
        response = client.get(self.PATH)

        assert response.status_code == 401
        assert response.json() == self.NOT_JOINED

    def test_is_401_for_a_device_id_sent_without_its_signature(
        self, client: Client, device: Device, player: Player
    ) -> None:
        self.start_playing(device, player)
        client.cookies[settings.DEVICE_COOKIE_NAME] = device.id

        response = client.get(self.PATH)

        assert response.status_code == 401
        assert response.json() == self.NOT_JOINED

    def test_the_cookie_decides_who_is_playing_not_the_request(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        someone_else = Player.objects.create(group=group, nickname="Nova")
        self.start_playing(device, player)

        response = as_device(device).get(
            self.PATH, {"id": someone_else.id, "player": someone_else.id}
        )

        assert response.json()["id"] == player.id

    def test_each_device_has_its_own_player(
        self,
        as_device: Callable[[Device], Client],
        group: Group,
        device: Device,
        player: Player,
    ) -> None:
        laptop = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )
        nova = Player.objects.create(group=group, nickname="Nova")
        self.start_playing(device, player)
        self.start_playing(laptop, nova)

        assert as_device(device).get(self.PATH).json()["nickname"] == "Comet"
        assert as_device(laptop).get(self.PATH).json()["nickname"] == "Nova"

    def test_a_device_in_another_group_doesnt_see_this_groups_player(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        another_group = Group.objects.create()
        their_device = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=another_group
        )
        self.start_playing(device, player)

        assert as_device(their_device).get(self.PATH).json() == self.NOBODY_PLAYING

    def test_takes_one_query_to_find_the_device_and_one_to_mark_it_seen(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        django_assert_num_queries: DjangoAssertNumQueries,
    ) -> None:
        self.start_playing(device, player)
        browser = as_device(device)

        with django_assert_num_queries(2):
            browser.get(self.PATH)

    def test_doesnt_take_a_post(self, lobby: Client) -> None:
        response = lobby.post(self.PATH, data={}, content_type="application/json")

        assert response.status_code == 405
        assert set(response["Allow"].split(", ")) == {"GET", "PUT", "DELETE"}
        assert response.json() == {"error": ErrorResponse.default_message(405)}

    def test_a_trailing_slash_is_a_different_address(self, client: Client) -> None:
        response = client.get(f"{self.PATH}/")

        assert response.status_code == 404
        assert response.json() == {"error": ErrorResponse.default_message(404)}

    def test_a_crash_is_a_500_that_doesnt_say_why(
        self, client: Client, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def crash(self: DeviceAuth, request: HttpRequest) -> None:
            raise RuntimeError("the secret reason")

        monkeypatch.setattr(DeviceAuth, "__call__", crash)
        client.raise_request_exception = False

        response = client.get(self.PATH)

        assert response.status_code == 500
        assert response.json() == {"error": ErrorResponse.default_message(500)}

    def test_picking_a_player_is_200_and_the_player(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = self.pick(as_device(device), player.id, self.new_session_id())

        assert response.status_code == 200
        assert response.json() == {"id": player.id, "nickname": "Comet", "avatar": {}}

    def test_picking_a_player_is_who_the_profile_then_returns(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)

        self.pick(browser, player.id, self.new_session_id())

        assert browser.get(self.PATH).json()["id"] == player.id

    def test_picking_a_player_records_the_session(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        session_id = self.new_session_id()

        self.pick(as_device(device), player.id, session_id)

        session = Session.objects.get()
        assert (session.id, session.device, session.player) == (
            session_id,
            device,
            player,
        )

    def test_picking_again_with_the_same_session_changes_nothing(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser, session_id = as_device(device), self.new_session_id()
        self.pick(browser, player.id, session_id)
        first_start = Session.objects.get().started_at

        response = self.pick(browser, player.id, session_id)

        assert response.status_code == 200
        assert Session.objects.get().started_at == first_start

    def test_someone_else_picking_themselves_takes_over_the_device(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")
        browser = as_device(device)
        self.pick(browser, player.id, self.new_session_id())

        self.pick(browser, nova.id, self.new_session_id())

        assert browser.get(self.PATH).json()["nickname"] == "Nova"
        assert Session.objects.count() == 2

    def test_picking_a_player_renews_the_devices_cookie(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = self.pick(as_device(device), player.id, self.new_session_id())

        cookie = response.cookies[settings.DEVICE_COOKIE_NAME]
        assert DeviceCookie(cookie.value).device_id == device.id
        assert cookie["max-age"] == settings.DEVICE_COOKIE_MAX_AGE.total_seconds()

    def test_a_session_someone_else_used_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")
        browser, session_id = as_device(device), self.new_session_id()
        self.pick(browser, player.id, session_id)

        response = self.pick(browser, nova.id, session_id)

        assert response.status_code == 422
        assert response.json() == {"error": Profile.SESSION_TAKEN}
        assert browser.get(self.PATH).json()["id"] == player.id

    def test_picking_another_groups_player_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        response = self.pick(as_device(device), outsider.id, self.new_session_id())

        assert response.status_code == 404
        assert not Session.objects.exists()

    def test_a_pick_that_doesnt_match_is_422_and_says_why(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        cases = [
            ({"session": self.new_session_id()}, "id is missing"),
            ({"id": player.id}, "session is missing"),
            (
                {"id": "Comet", "session": self.new_session_id()},
                "“Comet” is not a player id",
            ),
            ({"id": player.id, "session": "first"}, "“first” is not a session id"),
            ({"id": player.id, "session": player.id}, None),
        ]

        for body, sentence in cases:
            response = browser.put(
                self.PATH, data=body, content_type="application/json"
            )

            assert response.status_code == 422
            assert sentence is None or response.json() == {"error": sentence}
        assert browser.get(self.PATH).json() == self.NOBODY_PLAYING

    def test_picking_needs_a_device_that_has_joined(
        self, lobby: Client, player: Player
    ) -> None:
        response = self.pick(lobby, player.id, self.new_session_id())

        assert response.status_code == 401
        assert response.json() == self.NOT_JOINED

    def test_picking_from_another_site_is_403(
        self, client: Client, device: Device, player: Player
    ) -> None:
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = self.pick(client, player.id, self.new_session_id())

        assert response.status_code == 403
        device.refresh_from_db()
        assert device.current_player is None

    def test_stopping_is_204_and_then_nobody_is_playing(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        self.pick(browser, player.id, self.new_session_id())

        response = browser.delete(self.PATH)

        assert response.status_code == 204
        assert response.content == b""
        assert browser.get(self.PATH).json() == self.NOBODY_PLAYING

    def test_stopping_keeps_the_session_that_was_played(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        browser = as_device(device)
        self.pick(browser, player.id, self.new_session_id())

        browser.delete(self.PATH)

        assert Session.objects.count() == 1

    def test_stopping_when_nobody_is_playing_is_still_204(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        assert as_device(device).delete(self.PATH).status_code == 204

    def test_stopping_needs_a_device_that_has_joined(self, lobby: Client) -> None:
        assert lobby.delete(self.PATH).status_code == 401

    def test_stopping_from_another_site_is_403(
        self, client: Client, device: Device, player: Player
    ) -> None:
        self.start_playing(device, player)
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = client.delete(self.PATH)

        assert response.status_code == 403
        device.refresh_from_db()
        assert device.current_player == player
