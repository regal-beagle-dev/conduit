from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.events.models import Event, SetAsideEvent
from conduit.events.services import EventEnvelope, EventIntake
from conduit.groups.models import Group
from conduit.runs.models import Run


@pytest.mark.django_db
class TestEventIntake:
    @pytest.fixture
    def intake(self, group: Group) -> EventIntake:
        return EventIntake(group.id)

    @staticmethod
    def event(seq: int, **fields: Any) -> dict[str, Any]:
        return {
            "id": PrefixedId.generate(IdPrefix.EVENT),
            "seq": seq,
            "at": "2026-12-17T18:31:04Z",
            "type": "level",
            "level": "maze",
            "outcome": "started",
            **fields,
        }

    def test_files_an_event_under_its_run_exactly_as_it_was_sent(
        self, intake: EventIntake, run: Run
    ) -> None:
        sent = self.event(1)

        receipt = intake.take(run.id, [sent])

        filed = Event.objects.get()
        assert (receipt.accepted, receipt.set_aside) == (1, [])
        assert (filed.id, filed.run, filed.seq, filed.type) == (
            sent["id"],
            run,
            1,
            "level",
        )
        assert filed.data == sent

    def test_takes_any_type_any_skill_and_any_extra_data(
        self, intake: EventIntake, run: Run
    ) -> None:
        undeclared = [
            self.event(1, type="power-up", kind="mushroom", worth={"lives": 1}),
            self.event(2, type="answer", skill="spelling.made-up-yesterday"),
            self.event(3, type="answer", ms="quite fast", picked=["two", "things"]),
        ]

        receipt = intake.take(run.id, undeclared)

        assert (receipt.accepted, receipt.set_aside) == (3, [])
        kept = [event.data for event in Event.objects.order_by("seq")]
        assert kept == undeclared

    def test_takes_events_out_of_order_and_across_batches(
        self, intake: EventIntake, run: Run
    ) -> None:
        first, second, third, fourth = (self.event(seq) for seq in (1, 2, 3, 4))

        intake.take(run.id, [fourth, second])
        receipt = intake.take(run.id, [third, first])

        assert receipt.accepted == 2
        assert list(run.events.order_by("seq").values_list("seq", flat=True)) == [
            1,
            2,
            3,
            4,
        ]

    def test_an_exact_repeat_is_accepted_and_changes_nothing(
        self, intake: EventIntake, run: Run
    ) -> None:
        sent = self.event(1)
        intake.take(run.id, [sent])
        arrived = Event.objects.get().created_at

        receipt = intake.take(run.id, [dict(sent)])

        assert (receipt.accepted, receipt.set_aside) == (1, [])
        assert Event.objects.get().created_at == arrived
        assert not SetAsideEvent.objects.exists()

    def test_a_different_event_under_a_used_id_is_set_aside_and_kept(
        self, intake: EventIntake, run: Run
    ) -> None:
        sent = self.event(1)
        intake.take(run.id, [sent])
        changed = {**sent, "outcome": "passed"}

        receipt = intake.take(run.id, [changed])

        kept = SetAsideEvent.objects.get()
        assert receipt.accepted == 0
        assert receipt.set_aside == [kept]
        assert (kept.data, kept.reason) == (changed, EventIntake.ID_REUSED)
        assert Event.objects.get().data == sent

    def test_an_id_used_in_another_run_is_set_aside(
        self, intake: EventIntake, run: Run, session: Session
    ) -> None:
        another_run = Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game="tic-tac-toe",
            version="v1.0.1",
            started_at=timezone.now(),
        )
        sent = self.event(1)
        intake.take(run.id, [sent])

        receipt = intake.take(another_run.id, [sent])

        assert receipt.accepted == 0
        assert receipt.set_aside[0].reason == EventIntake.ID_REUSED
        assert Event.objects.get().run == run

    def test_a_second_event_on_a_taken_seq_is_set_aside_and_kept(
        self, intake: EventIntake, run: Run
    ) -> None:
        first, rival = self.event(7), self.event(7, outcome="failed")
        intake.take(run.id, [first])

        receipt = intake.take(run.id, [rival])

        kept = SetAsideEvent.objects.get()
        assert receipt.accepted == 0
        assert kept.reason == "seq 7 already belongs to another event in this run"
        assert kept.data == rival
        assert Event.objects.get().id == first["id"]

    def test_two_events_on_one_seq_in_the_same_batch_keep_the_first(
        self, intake: EventIntake, run: Run
    ) -> None:
        first, rival = self.event(7), self.event(7)

        receipt = intake.take(run.id, [first, rival])

        assert receipt.accepted == 1
        assert Event.objects.get().id == first["id"]
        assert SetAsideEvent.objects.get().data == rival

    def test_an_event_it_cant_file_is_set_aside_with_the_reason_and_the_rest_filed(
        self, intake: EventIntake, run: Run
    ) -> None:
        good, no_seq = self.event(1), self.event(2)
        del no_seq["seq"]

        receipt = intake.take(run.id, [no_seq, "not an event at all", good])

        assert receipt.accepted == 1
        assert [(kept.data, kept.reason) for kept in receipt.set_aside] == [
            (no_seq, EventEnvelope.BAD_SEQ),
            ("not an event at all", EventEnvelope.NOT_AN_OBJECT),
        ]
        assert SetAsideEvent.objects.count() == 2
        assert Event.objects.get().id == good["id"]

    def test_keeps_the_time_the_device_sent_even_when_it_is_in_the_future(
        self, intake: EventIntake, run: Run
    ) -> None:
        sent = self.event(1, at="2099-01-01T00:00:00Z")

        intake.take(run.id, [sent])

        filed = Event.objects.get()
        assert abs(timezone.now() - filed.at) < timedelta(seconds=5)
        assert filed.data["at"] == "2099-01-01T00:00:00Z"

    def test_takes_a_hundred_events_at_once(
        self, intake: EventIntake, run: Run
    ) -> None:
        receipt = intake.take(run.id, [self.event(seq) for seq in range(1, 101)])

        assert receipt.accepted == 100
        assert Event.objects.count() == 100

    def test_refuses_more_than_a_hundred_and_keeps_none(
        self, intake: EventIntake, run: Run
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            intake.take(run.id, [self.event(seq) for seq in range(1, 102)])

        assert (refusal.value.status, refusal.value.message) == (
            413,
            EventIntake.TOO_MANY,
        )
        assert not Event.objects.exists()

    def test_takes_an_empty_batch(self, intake: EventIntake, run: Run) -> None:
        receipt = intake.take(run.id, [])

        assert (receipt.accepted, receipt.set_aside) == (0, [])

    def test_events_for_a_run_that_hasnt_arrived_say_to_send_it_first(
        self, intake: EventIntake
    ) -> None:
        missing = PrefixedId.generate(IdPrefix.RUN)

        with pytest.raises(ApiError) as refusal:
            intake.take(missing, [self.event(1)])

        assert refusal.value.status == 404
        assert missing in refusal.value.message
        assert not Event.objects.exists()
        assert not SetAsideEvent.objects.exists()

    def test_another_groups_run_is_no_such_thing(self, run: Run) -> None:
        strangers = EventIntake(Group.objects.create().id)

        with pytest.raises(ApiError) as refusal:
            strangers.take(run.id, [self.event(1)])

        assert refusal.value.status == 404
        assert not Event.objects.exists()

    def test_refuses_an_id_that_isnt_a_run_id(
        self, intake: EventIntake, session: Session
    ) -> None:
        with pytest.raises(InvalidId):
            intake.take(session.id, [self.event(1)])
