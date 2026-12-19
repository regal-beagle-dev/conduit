from datetime import timedelta

import pytest
from pytest_django import DjangoAssertNumQueries

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.events.models import Event
from conduit.events.services import PlayedRuns, RunState
from conduit.runs.models import Run


@pytest.mark.django_db
class TestPlayedRuns:
    @staticmethod
    def played(session: Session, game: str = "tic-tac-toe") -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.0.1",
            started_at=session.started_at,
        )

    @staticmethod
    def happened(run: Run, seq: int, kind: str = "level") -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=run.started_at + timedelta(seconds=seq),
            type=kind,
            data={},
        )

    def test_gives_each_run_a_status_holding_its_own_events(
        self, session: Session
    ) -> None:
        won = self.played(session)
        first, last = self.happened(won, 1), self.happened(won, 2, kind="finish")
        other = self.played(session)
        only = self.happened(other, 1)

        statuses = {
            status.run: status for status in PlayedRuns(Run.objects.all()).statuses()
        }

        assert statuses[won].events == [first, last]
        assert statuses[other].events == [only]

    def test_hands_a_runs_events_over_in_order_of_seq(self, session: Session) -> None:
        run = self.played(session)
        for seq in (3, 1, 2):
            self.happened(run, seq)

        (status,) = PlayedRuns(Run.objects.all()).statuses()

        assert [event.seq for event in status.events] == [1, 2, 3]

    def test_a_run_with_no_events_still_gets_a_status(self, session: Session) -> None:
        run = self.played(session)

        (status,) = PlayedRuns(Run.objects.all()).statuses()

        assert (status.run, status.events) == (run, [])

    def test_loads_only_the_runs_it_was_asked_for(self, session: Session) -> None:
        wanted = self.played(session, "escape-moria")
        self.happened(wanted, 1)
        self.happened(self.played(session), 1)

        statuses = PlayedRuns(Run.objects.filter(game="escape-moria")).statuses()

        assert [status.run for status in statuses] == [wanted]

    def test_a_status_it_hands_back_needs_nothing_more_from_the_database(
        self, session: Session, django_assert_num_queries: DjangoAssertNumQueries
    ) -> None:
        run = self.played(session)
        self.happened(run, 1)
        finish = self.happened(run, 2, kind="finish")
        (status,) = PlayedRuns(Run.objects.all()).statuses()

        with django_assert_num_queries(0):
            assert status.state() == RunState.COMPLETE
            assert status.finish == finish

    def test_takes_two_queries_however_many_runs_there_are(
        self, session: Session, django_assert_num_queries: DjangoAssertNumQueries
    ) -> None:
        for _ in range(5):
            self.happened(self.played(session), 1)

        with django_assert_num_queries(2):
            assert len(PlayedRuns(Run.objects.all()).statuses()) == 5
