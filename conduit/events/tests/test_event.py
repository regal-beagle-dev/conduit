import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.events.models import Event
from conduit.runs.models import Run


@pytest.mark.django_db
class TestEvent:
    @staticmethod
    def record(run: Run, seq: int, **fields: object) -> Event:
        return Event.objects.create(
            **{
                "id": PrefixedId.generate(IdPrefix.EVENT),
                "run": run,
                "seq": seq,
                "at": timezone.now(),
                "type": "level",
                "data": {"level": "maze", "outcome": "started"},
                **fields,
            }
        )

    def test_is_one_thing_that_happened_during_a_run(self, run: Run) -> None:
        event = self.record(run, 1)

        assert list(run.events.all()) == [event]

    def test_keeps_whatever_the_game_sent(self, run: Run) -> None:
        anything = {"type": "power-up", "kind": "🍄", "stack": [1, {"deep": None}]}

        event = self.record(run, 1, type="power-up", data=anything)

        event.refresh_from_db()
        assert event.data == anything

    def test_records_when_it_arrived(self, run: Run) -> None:
        event = self.record(run, 1)

        assert event.created_at is not None

    def test_is_called_by_its_type_seq_and_id(self, run: Run) -> None:
        event = self.record(run, 7, type="answer")

        assert str(event) == f"answer 7 ({event.id})"

    def test_the_database_refuses_two_events_on_one_seq_of_a_run(
        self, run: Run
    ) -> None:
        self.record(run, 7)

        with (
            pytest.raises(IntegrityError, match="events_event_one_per_seq"),
            transaction.atomic(),
        ):
            self.record(run, 7)

    def test_the_database_refuses_a_seq_below_1(self, run: Run) -> None:
        with (
            pytest.raises(IntegrityError, match="events_event_seq_counts_from_1"),
            transaction.atomic(),
        ):
            self.record(run, 0)

    def test_the_database_refuses_an_id_of_another_kind(self, run: Run) -> None:
        with (
            pytest.raises(IntegrityError, match="events_event_id_is_evt"),
            transaction.atomic(),
        ):
            self.record(run, 1, id=PrefixedId.generate(IdPrefix.RUN))

    def test_keeps_its_run_from_being_deleted(self, run: Run) -> None:
        self.record(run, 1)

        with pytest.raises(ProtectedError):
            run.delete()
