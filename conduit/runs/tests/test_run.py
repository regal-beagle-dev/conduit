import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.runs.models import Run


@pytest.mark.django_db
class TestRun:
    @pytest.fixture
    def run(self, session: Session) -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game="tic-tac-toe",
            version="v1.0.1",
            started_at=timezone.now(),
        )

    def test_is_one_game_played_once_within_a_session(
        self, run: Run, session: Session
    ) -> None:
        assert list(session.runs.all()) == [run]

    def test_is_called_by_its_game_and_id(self, run: Run) -> None:
        assert str(run) == f"tic-tac-toe ({run.id})"

    def test_is_not_given_an_id_by_the_api(self) -> None:
        assert Run().id == ""

    def test_the_database_refuses_an_id_of_another_kind(self, session: Session) -> None:
        with (
            pytest.raises(IntegrityError, match="runs_run_id_is_run"),
            transaction.atomic(),
        ):
            Run.objects.create(
                id=PrefixedId.generate(IdPrefix.SESSION),
                session=session,
                game="tic-tac-toe",
                version="v1.0.1",
                started_at=timezone.now(),
            )

    def test_keeps_its_session_from_being_deleted(
        self, run: Run, session: Session
    ) -> None:
        with pytest.raises(ProtectedError):
            session.delete()
