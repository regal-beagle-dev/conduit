from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from django.conf import settings
from django.test import Client
from django.utils import timezone

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.services import SessionRecorder
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestRecordSession:
    STARTED = "2026-12-17T18:29:40Z"

    @pytest.fixture
    def session_id(self) -> str:
        return PrefixedId.generate(IdPrefix.SESSION)

    @staticmethod
    def path_for(session_id: str) -> str:
        return f"/api/v1/sessions/{session_id}"

    @staticmethod
    def record(browser: Client, session_id: str, body: object) -> object:
        return browser.put(
            TestRecordSession.path_for(session_id),
            data=body,
            content_type="application/json",
        )

    def body_for(self, device: Device, player: Player) -> dict[str, str]:
        return {"device": device.id, "player": player.id, "startedAt": self.STARTED}

    def test_recording_is_204_with_no_body(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        session_id: str,
    ) -> None:
        response = self.record(
            as_device(device), session_id, self.body_for(device, player)
        )

        assert response.status_code == 204
        assert response.content == b""

    def test_recording_keeps_the_devices_own_start_time(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        session_id: str,
    ) -> None:
        body = {
            **self.body_for(device, player),
            "startedAt": "2026-12-17T18:29:40.250Z",
        }

        self.record(as_device(device), session_id, body)

        session = Session.objects.get()
        assert (session.id, session.device, session.player) == (
            session_id,
            device,
            player,
        )
        assert session.started_at == datetime(
            2026, 12, 17, 18, 29, 40, 250_000, tzinfo=UTC
        )

    def test_recording_does_not_change_who_is_playing(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        session_id: str,
    ) -> None:
        self.record(as_device(device), session_id, self.body_for(device, player))

        device.refresh_from_db()
        assert device.current_player is None

    def test_a_device_can_send_a_session_played_on_another_device_in_its_group(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
        session_id: str,
    ) -> None:
        offline_laptop = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )

        response = self.record(
            as_device(device), session_id, self.body_for(offline_laptop, player)
        )

        assert response.status_code == 204
        assert Session.objects.get().device == offline_laptop

    def test_sending_the_same_session_again_changes_nothing(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        session_id: str,
    ) -> None:
        browser, body = as_device(device), self.body_for(device, player)
        self.record(browser, session_id, body)

        response = self.record(
            browser, session_id, {**body, "startedAt": "2026-12-17T19:00:00Z"}
        )

        assert response.status_code == 204
        assert Session.objects.get().started_at == datetime(
            2026, 12, 17, 18, 29, 40, tzinfo=UTC
        )

    def test_a_session_a_pick_already_recorded_keeps_the_time_the_pick_arrived(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        session_id: str,
    ) -> None:
        browser = as_device(device)
        browser.put(
            "/api/v1/profile",
            data={"id": player.id, "session": session_id},
            content_type="application/json",
        )
        arrived = Session.objects.get().started_at

        response = self.record(browser, session_id, self.body_for(device, player))

        assert response.status_code == 204
        assert Session.objects.get().started_at == arrived

    def test_a_session_that_names_a_different_player_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        group: Group,
        session_id: str,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")
        browser = as_device(device)
        self.record(browser, session_id, self.body_for(device, player))

        response = self.record(browser, session_id, self.body_for(device, nova))

        assert response.status_code == 422
        assert response.json() == {"error": SessionRecorder.TAKEN}
        assert Session.objects.get().player == player

    def test_a_start_in_the_future_is_recorded_as_when_it_arrived(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        session_id: str,
    ) -> None:
        body = {**self.body_for(device, player), "startedAt": "2099-01-01T00:00:00Z"}

        response = self.record(as_device(device), session_id, body)

        assert response.status_code == 204
        recorded = Session.objects.get().started_at
        assert abs(timezone.now() - recorded) < timedelta(seconds=5)

    def test_a_player_or_device_outside_the_group_is_404(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        session_id: str,
    ) -> None:
        elsewhere = Group.objects.create()
        outsider = Player.objects.create(group=elsewhere, nickname="Vega")
        their_device = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=elsewhere
        )
        browser = as_device(device)

        for body in (
            self.body_for(device, outsider),
            self.body_for(their_device, player),
        ):
            response = self.record(browser, session_id, body)

            assert response.status_code == 404
            assert "error" in response.json()
        assert not Session.objects.exists()

    def test_a_session_that_doesnt_match_is_422_and_says_why(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        session_id: str,
    ) -> None:
        browser, body = as_device(device), self.body_for(device, player)
        time_sentence = "startedAt must be a time like 2026-12-17T18:30:00Z"
        cases = [
            (session_id, {**body, "startedAt": "last Tuesday"}, time_sentence),
            (session_id, {**body, "startedAt": "2026-12-17"}, time_sentence),
            (
                session_id,
                {"device": device.id, "player": player.id},
                "startedAt is missing",
            ),
            (
                session_id,
                {**body, "device": player.id},
                f"“{player.id}” is not a device id",
            ),
            (session_id, {**body, "player": "Comet"}, "“Comet” is not a player id"),
            ("first", body, "“first” is not a session id"),
        ]

        for sent_id, sent_body, sentence in cases:
            response = self.record(browser, sent_id, sent_body)

            assert response.status_code == 422
            assert response.json() == {"error": sentence}
        assert not Session.objects.exists()

    def test_recording_needs_a_device_that_has_joined(
        self, lobby: Client, device: Device, player: Player, session_id: str
    ) -> None:
        response = self.record(lobby, session_id, self.body_for(device, player))

        assert response.status_code == 401
        assert not Session.objects.exists()

    def test_recording_from_another_site_is_403(
        self, client: Client, device: Device, player: Player, session_id: str
    ) -> None:
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = self.record(client, session_id, self.body_for(device, player))

        assert response.status_code == 403
        assert not Session.objects.exists()
