from datetime import datetime, timedelta

import pytest
from django.utils import timezone
from pytest_django import DjangoAssertNumQueries

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.events.models import Event, SetAsideEvent
from conduit.events.services import RunState, RunStatus
from conduit.runs.models import Run


@pytest.mark.django_db
class TestRunStatus:
    @pytest.fixture
    def began(self, run: Run) -> datetime:
        return run.started_at

    @staticmethod
    def happened(run: Run, seq: int, kind: str = "level", minutes: int = 0) -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=run.started_at + timedelta(minutes=minutes),
            type=kind,
            data={},
        )

    def test_a_run_that_just_started_is_being_played(
        self, run: Run, began: datetime
    ) -> None:
        assert RunStatus(run).state(began + timedelta(minutes=1)) == RunState.PLAYING

    def test_a_run_with_every_seq_and_no_finish_yet_is_being_played(
        self, run: Run, began: datetime
    ) -> None:
        self.happened(run, 1)
        self.happened(run, 2, minutes=5)

        assert RunStatus(run).state(began + timedelta(minutes=10)) == RunState.PLAYING

    def test_a_run_with_a_finish_and_every_seq_up_to_it_is_complete(
        self, run: Run
    ) -> None:
        self.happened(run, 1)
        self.happened(run, 2)
        self.happened(run, 3, kind="finish")

        assert RunStatus(run).state() == RunState.COMPLETE

    def test_a_run_that_is_only_a_finish_is_complete(self, run: Run) -> None:
        self.happened(run, 1, kind="finish")

        assert RunStatus(run).state() == RunState.COMPLETE

    def test_a_run_with_a_finish_but_a_seq_missing_is_incomplete(
        self, run: Run
    ) -> None:
        self.happened(run, 1)
        self.happened(run, 3, kind="finish")

        assert RunStatus(run).state() == RunState.INCOMPLETE

    def test_a_run_missing_a_seq_is_incomplete_before_any_finish(
        self, run: Run, began: datetime
    ) -> None:
        self.happened(run, 1)
        self.happened(run, 3)

        assert RunStatus(run).state(began + timedelta(minutes=1)) == (
            RunState.INCOMPLETE
        )

    def test_a_run_missing_a_seq_stays_incomplete_however_long_it_is_silent(
        self, run: Run, began: datetime
    ) -> None:
        self.happened(run, 2)

        assert RunStatus(run).state(began + timedelta(days=3)) == RunState.INCOMPLETE

    def test_a_run_with_no_finish_is_abandoned_after_30_minutes_of_silence(
        self, run: Run, began: datetime
    ) -> None:
        self.happened(run, 1, minutes=10)

        still_playing = RunStatus(run).state(began + timedelta(minutes=39))
        abandoned = RunStatus(run).state(began + timedelta(minutes=40))

        assert (still_playing, abandoned) == (RunState.PLAYING, RunState.ABANDONED)

    def test_a_run_with_no_events_is_abandoned_30_minutes_after_it_started(
        self, run: Run, began: datetime
    ) -> None:
        assert RunStatus(run).state(began + timedelta(minutes=30)) == (
            RunState.ABANDONED
        )

    def test_silence_goes_by_when_things_happened_not_when_they_arrived(
        self, run: Run
    ) -> None:
        Run.objects.filter(pk=run.pk).update(
            started_at=timezone.now() - timedelta(days=3)
        )
        run.refresh_from_db()
        arrived_just_now = self.happened(run, 1, minutes=5)

        assert timezone.now() - arrived_just_now.created_at < timedelta(seconds=5)
        assert RunStatus(run).state() == RunState.ABANDONED

    def test_a_late_finish_turns_an_abandoned_run_complete(
        self, run: Run, began: datetime
    ) -> None:
        self.happened(run, 1)
        much_later = began + timedelta(days=3)
        assert RunStatus(run).state(much_later) == RunState.ABANDONED

        self.happened(run, 2, kind="finish", minutes=4)

        assert RunStatus(run).state(much_later) == RunState.COMPLETE

    def test_a_late_event_that_fills_the_gap_turns_an_incomplete_run_complete(
        self, run: Run
    ) -> None:
        self.happened(run, 1)
        self.happened(run, 3, kind="finish")
        assert RunStatus(run).state() == RunState.INCOMPLETE

        self.happened(run, 2)

        assert RunStatus(run).state() == RunState.COMPLETE

    def test_an_event_that_was_set_aside_does_not_fill_its_seq(self, run: Run) -> None:
        self.happened(run, 1)
        SetAsideEvent.objects.create(
            run=run, data={"seq": 2, "type": "level"}, reason="id must be an event id"
        )
        self.happened(run, 3, kind="finish")

        assert RunStatus(run).state() == RunState.INCOMPLETE

    def test_only_the_seqs_up_to_the_finish_decide_whether_it_is_complete(
        self, run: Run
    ) -> None:
        self.happened(run, 1)
        self.happened(run, 2, kind="finish")
        self.happened(run, 4)

        assert RunStatus(run).state() == RunState.COMPLETE

    def test_works_from_events_it_is_handed_without_asking_the_database(
        self, run: Run, django_assert_num_queries: DjangoAssertNumQueries
    ) -> None:
        loaded = [self.happened(run, 1), self.happened(run, 2, kind="finish")]

        with django_assert_num_queries(0):
            state = RunStatus(run, loaded).state()

        assert state == RunState.COMPLETE

    def test_judges_only_the_events_it_is_handed(self, run: Run) -> None:
        first = self.happened(run, 1)
        self.happened(run, 2, kind="finish")

        assert RunStatus(run, [first]).state(run.started_at) == RunState.PLAYING

    def test_the_finish_is_the_event_that_ended_the_run(self, run: Run) -> None:
        self.happened(run, 1)
        ended_by = self.happened(run, 2, kind="finish")

        assert RunStatus(run).finish == ended_by

    def test_a_run_with_two_finishes_ended_at_the_first(self, run: Run) -> None:
        later = self.happened(run, 2, kind="finish")
        first = self.happened(run, 1, kind="finish")

        assert RunStatus(run, [later, first]).finish == first
        assert RunStatus(run).finish == first

    def test_a_run_nobody_finished_has_no_finish(self, run: Run) -> None:
        self.happened(run, 1)

        assert RunStatus(run).finish is None

    def test_finds_the_finish_among_the_events_it_is_handed(
        self, run: Run, django_assert_num_queries: DjangoAssertNumQueries
    ) -> None:
        loaded = [self.happened(run, 1), self.happened(run, 2, kind="finish")]

        with django_assert_num_queries(0):
            finish = RunStatus(run, loaded).finish

        assert finish == loaded[1]
