from collections.abc import Callable
from typing import Any

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.errors import ErrorResponse
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.events.models import Event, SetAsideEvent
from conduit.events.services import EventEnvelope, EventIntake
from conduit.runs.models import Run


@pytest.mark.django_db
class TestRecordEvents:
    CONTRACT_EXAMPLE = {
        "id": "evt_qp2ocBwjYsyAcfWVpdrhLZdf",
        "seq": 7,
        "at": "2026-12-17T18:31:04Z",
        "type": "answer",
        "skill": "math.multiply",
        "question": "7 × 8",
        "choices": ["54", "56", "63", "48"],
        "correct": "56",
        "picked": "54",
        "attempt": 1,
        "ms": 4210,
    }

    @staticmethod
    def path_for(run_id: str) -> str:
        return f"/api/v1/runs/{run_id}/events"

    @staticmethod
    def send(browser: Client, run_id: str, body: object) -> Any:
        return browser.post(
            TestRecordEvents.path_for(run_id),
            data=body,
            content_type="application/json",
        )

    @staticmethod
    def event(seq: float, **fields: Any) -> dict[str, Any]:
        return {
            "id": PrefixedId.generate(IdPrefix.EVENT),
            "seq": seq,
            "at": "2026-12-17T18:31:04Z",
            "type": "level",
            **fields,
        }

    def test_sending_the_contracts_example_is_200_and_one_accepted(
        self, as_device: Callable[[Device], Client], device: Device, run: Run
    ) -> None:
        response = self.send(
            as_device(device), run.id, {"events": [self.CONTRACT_EXAMPLE]}
        )

        assert response.status_code == 200
        assert response.json() == {"accepted": 1, "setAside": []}
        assert Event.objects.get().data == self.CONTRACT_EXAMPLE

    def test_an_event_it_cant_file_comes_back_with_its_id_and_the_reason(
        self, as_device: Callable[[Device], Client], device: Device, run: Run
    ) -> None:
        good = self.event(1)
        fractional_seq = self.event(2.5)

        response = self.send(
            as_device(device), run.id, {"events": [good, fractional_seq]}
        )

        assert response.status_code == 200
        assert response.json() == {
            "accepted": 1,
            "setAside": [{"id": fractional_seq["id"], "reason": EventEnvelope.BAD_SEQ}],
        }
        assert SetAsideEvent.objects.get().data == fractional_seq

    def test_an_event_with_no_id_comes_back_with_a_null_id(
        self, as_device: Callable[[Device], Client], device: Device, run: Run
    ) -> None:
        response = self.send(
            as_device(device), run.id, {"events": [{"seq": 1, "type": "level"}]}
        )

        assert response.json() == {
            "accepted": 0,
            "setAside": [{"id": None, "reason": EventEnvelope.BAD_ID}],
        }

    def test_events_can_arrive_after_someone_else_started_playing(
        self, as_device: Callable[[Device], Client], device: Device, run: Run
    ) -> None:
        device.current_player = device.group.players.create(nickname="Nova")
        device.save()

        response = self.send(as_device(device), run.id, {"events": [self.event(1)]})

        assert response.json()["accepted"] == 1
        assert Event.objects.get().run.session.player == run.session.player

    def test_an_empty_batch_is_200_and_nothing_accepted(
        self, as_device: Callable[[Device], Client], device: Device, run: Run
    ) -> None:
        response = self.send(as_device(device), run.id, {"events": []})

        assert response.status_code == 200
        assert response.json() == {"accepted": 0, "setAside": []}

    def test_more_than_a_hundred_events_is_413(
        self, as_device: Callable[[Device], Client], device: Device, run: Run
    ) -> None:
        too_many = [self.event(seq) for seq in range(1, 102)]

        response = self.send(as_device(device), run.id, {"events": too_many})

        assert response.status_code == 413
        assert response.json() == {"error": EventIntake.TOO_MANY}
        assert not Event.objects.exists()

    def test_events_for_a_run_that_hasnt_arrived_are_404_and_say_to_send_it(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        missing = PrefixedId.generate(IdPrefix.RUN)

        response = self.send(as_device(device), missing, {"events": [self.event(1)]})

        assert response.status_code == 404
        assert response.json() == {
            "error": f"Run {missing} isn't here yet, or it belongs to another "
            "group. Send it first"
        }

    @pytest.mark.parametrize(
        ("body", "sentence"),
        [
            ({}, "events is missing"),
            ({"events": "seven"}, "events isn't what this call expects"),
            ("{not json", "The request body isn't JSON"),
        ],
    )
    def test_a_body_that_doesnt_match_is_422_and_says_why(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        run: Run,
        body: object,
        sentence: str,
    ) -> None:
        response = self.send(as_device(device), run.id, body)

        assert response.status_code == 422
        assert response.json() == {"error": sentence}

    def test_an_id_that_isnt_a_run_id_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = self.send(as_device(device), device.id, {"events": []})

        assert response.status_code == 422
        assert response.json() == {"error": f"“{device.id}” is not a run id"}

    def test_sending_needs_a_device_that_has_joined(
        self, lobby: Client, run: Run
    ) -> None:
        response = self.send(lobby, run.id, {"events": [self.event(1)]})

        assert response.status_code == 401
        assert not Event.objects.exists()

    def test_sending_from_another_site_is_403(
        self, client: Client, device: Device, run: Run
    ) -> None:
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        response = self.send(client, run.id, {"events": [self.event(1)]})

        assert response.status_code == 403
        assert response.json() == {"error": ErrorResponse.default_message(403)}
        assert not Event.objects.exists()
