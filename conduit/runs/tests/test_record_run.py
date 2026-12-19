from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from django.conf import settings
from django.test import Client
from django.utils import timezone

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.runs.api.schemas import RunSchemaInbound
from conduit.runs.models import Run
from conduit.runs.services import RunRecorder


@pytest.mark.django_db
class TestRecordRun:
    @pytest.fixture
    def run_id(self) -> str:
        return PrefixedId.generate(IdPrefix.RUN)

    @staticmethod
    def path_for(run_id: str) -> str:
        return f"/api/v1/runs/{run_id}"

    @staticmethod
    def record(browser: Client, run_id: str, body: object) -> object:
        return browser.put(
            TestRecordRun.path_for(run_id), data=body, content_type="application/json"
        )

    @staticmethod
    def body_for(session: Session) -> dict[str, object]:
        return {
            "session": session.id,
            "room": None,
            "game": "tic-tac-toe",
            "version": "v1.0.1",
            "startedAt": "2026-12-17T18:30:00Z",
        }

    def test_recording_is_204_with_no_body(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        run_id: str,
    ) -> None:
        response = self.record(as_device(device), run_id, self.body_for(session))

        assert response.status_code == 204
        assert response.content == b""

    def test_recording_keeps_what_the_device_sent(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        run_id: str,
    ) -> None:
        body = {**self.body_for(session), "startedAt": "2026-12-17T18:30:00.125Z"}

        self.record(as_device(device), run_id, body)

        run = Run.objects.get()
        assert (run.id, run.session, run.game, run.version) == (
            run_id,
            session,
            "tic-tac-toe",
            "v1.0.1",
        )
        assert run.started_at == datetime(2026, 12, 17, 18, 30, 0, 125_000, tzinfo=UTC)

    def test_a_run_can_arrive_after_someone_else_started_playing(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        group: Group,
        run_id: str,
    ) -> None:
        nova = group.players.create(nickname="Nova")
        device.current_player = nova
        device.save()

        response = self.record(as_device(device), run_id, self.body_for(session))

        assert response.status_code == 204
        assert Run.objects.get().session.player == session.player

    def test_a_game_the_api_has_never_heard_of_is_taken(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        run_id: str,
    ) -> None:
        body = {**self.body_for(session), "game": "a-brand-new-game"}

        assert self.record(as_device(device), run_id, body).status_code == 204
        assert Run.objects.get().game == "a-brand-new-game"

    def test_sending_the_same_run_again_changes_nothing(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        run_id: str,
    ) -> None:
        browser, body = as_device(device), self.body_for(session)
        self.record(browser, run_id, body)

        response = self.record(
            browser, run_id, {**body, "startedAt": "2026-12-17T19:00:00Z"}
        )

        assert response.status_code == 204
        assert Run.objects.get().started_at == datetime(
            2026, 12, 17, 18, 30, 0, tzinfo=UTC
        )

    def test_a_run_that_names_a_different_game_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        run_id: str,
    ) -> None:
        browser, body = as_device(device), self.body_for(session)
        self.record(browser, run_id, body)

        response = self.record(browser, run_id, {**body, "game": "escape-moria"})

        assert response.status_code == 422
        assert response.json() == {"error": RunRecorder.TAKEN}
        assert Run.objects.get().game == "tic-tac-toe"

    def test_a_run_whose_session_hasnt_arrived_is_404_and_says_to_send_it(
        self, as_device: Callable[[Device], Client], device: Device, run_id: str
    ) -> None:
        missing = PrefixedId.generate(IdPrefix.SESSION)
        body = {
            "session": missing,
            "game": "tic-tac-toe",
            "version": "v1.0.1",
            "startedAt": "2026-12-17T18:30:00Z",
        }

        response = self.record(as_device(device), run_id, body)

        assert response.status_code == 404
        assert response.json() == {
            "error": f"Session {missing} isn't here yet, or it belongs to another "
            "group. Send it first"
        }
        assert not Run.objects.exists()

    def test_a_run_goes_through_once_its_session_has_been_sent(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        group: Group,
        run_id: str,
    ) -> None:
        player = group.players.create(nickname="Comet")
        late_session = PrefixedId.generate(IdPrefix.SESSION)
        browser = as_device(device)
        run = {
            "session": late_session,
            "game": "tic-tac-toe",
            "version": "v1.0.1",
            "startedAt": "2026-12-17T18:30:00Z",
        }
        assert self.record(browser, run_id, run).status_code == 404

        browser.put(
            f"/api/v1/sessions/{late_session}",
            data={
                "device": device.id,
                "player": player.id,
                "startedAt": "2026-12-17T18:29:40Z",
            },
            content_type="application/json",
        )

        assert self.record(browser, run_id, run).status_code == 204
        assert Run.objects.get().session_id == late_session

    def test_a_start_in_the_future_is_recorded_as_when_it_arrived(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        run_id: str,
    ) -> None:
        body = {**self.body_for(session), "startedAt": "2099-01-01T00:00:00Z"}

        self.record(as_device(device), run_id, body)

        recorded = Run.objects.get().started_at
        assert abs(timezone.now() - recorded) < timedelta(seconds=5)

    def test_a_run_that_doesnt_match_is_422_and_says_why(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        run_id: str,
    ) -> None:
        browser, body = as_device(device), self.body_for(session)
        cases = [
            (
                run_id,
                {**body, "room": "rom_2EPRDw3pe1X3GnxBfUpHgo30"},
                "room must be null",
            ),
            (run_id, {**body, "game": "Tic Tac Toe"}, RunSchemaInbound.NOT_A_GAME_NAME),
            (run_id, {**body, "version": "  "}, "version must not be blank"),
            (
                run_id,
                {**body, "startedAt": "teatime"},
                "startedAt must be a time like 2026-12-17T18:30:00Z",
            ),
            (
                run_id,
                {**body, "session": device.id},
                f"“{device.id}” is not a session id",
            ),
            (session.id, body, f"“{session.id}” is not a run id"),
        ]

        for sent_id, sent_body, sentence in cases:
            response = self.record(browser, sent_id, sent_body)

            assert response.status_code == 422
            assert response.json() == {"error": sentence}
        assert not Run.objects.exists()

    def test_recording_needs_a_device_that_has_joined(
        self, lobby: Client, session: Session, run_id: str
    ) -> None:
        response = self.record(lobby, run_id, self.body_for(session))

        assert response.status_code == 401
        assert not Run.objects.exists()

    def test_recording_from_another_site_is_403(
        self, client: Client, device: Device, session: Session, run_id: str
    ) -> None:
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = self.record(client, run_id, self.body_for(session))

        assert response.status_code == 403
        assert not Run.objects.exists()
