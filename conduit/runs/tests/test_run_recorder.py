from datetime import UTC, datetime, timedelta

import pytest
from django.utils import timezone

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.runs.models import Run
from conduit.runs.services import RunRecorder


@pytest.mark.django_db
class TestRunRecorder:
    LAST_WEEK = datetime(2026, 12, 10, 18, 30, 0, tzinfo=UTC)

    @pytest.fixture
    def run_id(self) -> str:
        return PrefixedId.generate(IdPrefix.RUN)

    @pytest.fixture
    def recorder(self, group: Group) -> RunRecorder:
        return RunRecorder(group.id)

    @staticmethod
    def assert_taken(refusal: pytest.ExceptionInfo[ApiError]) -> None:
        assert (refusal.value.status, refusal.value.message) == (
            422,
            RunRecorder.TAKEN,
        )

    def test_records_a_game_played_in_a_session(
        self, recorder: RunRecorder, run_id: str, session: Session
    ) -> None:
        run = recorder.record(
            run_id, session.id, "tic-tac-toe", "v1.0.1", self.LAST_WEEK
        )

        assert Run.objects.get() == run
        assert (run.id, run.session, run.game, run.version, run.started_at) == (
            run_id,
            session,
            "tic-tac-toe",
            "v1.0.1",
            self.LAST_WEEK,
        )

    def test_a_start_in_the_future_is_recorded_as_now(
        self, recorder: RunRecorder, run_id: str, session: Session
    ) -> None:
        next_year = timezone.now() + timedelta(days=365)

        run = recorder.record(run_id, session.id, "tic-tac-toe", "v1.0.1", next_year)

        assert abs(timezone.now() - run.started_at) < timedelta(seconds=5)

    def test_the_same_run_sent_again_changes_nothing(
        self, recorder: RunRecorder, run_id: str, session: Session
    ) -> None:
        recorder.record(run_id, session.id, "tic-tac-toe", "v1.0.1", self.LAST_WEEK)

        again = recorder.record(
            run_id,
            session.id,
            "tic-tac-toe",
            "v1.0.2",
            self.LAST_WEEK + timedelta(minutes=5),
        )

        assert Run.objects.count() == 1
        assert (again.version, again.started_at) == ("v1.0.1", self.LAST_WEEK)

    def test_refuses_a_run_that_names_a_different_game(
        self, recorder: RunRecorder, run_id: str, session: Session
    ) -> None:
        recorder.record(run_id, session.id, "tic-tac-toe", "v1.0.1", self.LAST_WEEK)

        with pytest.raises(ApiError) as refusal:
            recorder.record(
                run_id, session.id, "escape-moria", "v1.0.1", self.LAST_WEEK
            )

        self.assert_taken(refusal)
        assert Run.objects.get().game == "tic-tac-toe"

    def test_refuses_a_run_that_names_a_different_session(
        self,
        recorder: RunRecorder,
        run_id: str,
        session: Session,
        device: Device,
        player: Player,
    ) -> None:
        another_session = Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=device,
            player=player,
            started_at=timezone.now(),
        )
        recorder.record(run_id, session.id, "tic-tac-toe", "v1.0.1", self.LAST_WEEK)

        with pytest.raises(ApiError) as refusal:
            recorder.record(
                run_id, another_session.id, "tic-tac-toe", "v1.0.1", self.LAST_WEEK
            )

        self.assert_taken(refusal)
        assert Run.objects.get().session == session

    def test_a_run_whose_session_hasnt_arrived_is_no_such_thing(
        self, recorder: RunRecorder, run_id: str
    ) -> None:
        missing = PrefixedId.generate(IdPrefix.SESSION)

        with pytest.raises(ApiError) as refusal:
            recorder.record(run_id, missing, "tic-tac-toe", "v1.0.1", self.LAST_WEEK)

        assert refusal.value.status == 404
        assert missing in refusal.value.message
        assert "Send it first" in refusal.value.message
        assert not Run.objects.exists()

    def test_another_groups_session_is_no_such_thing(
        self, run_id: str, session: Session
    ) -> None:
        another_groups_recorder = RunRecorder(Group.objects.create().id)

        with pytest.raises(ApiError) as refusal:
            another_groups_recorder.record(
                run_id, session.id, "tic-tac-toe", "v1.0.1", self.LAST_WEEK
            )

        assert refusal.value.status == 404
        assert not Run.objects.exists()

    def test_refuses_ids_of_the_wrong_kind(
        self, recorder: RunRecorder, run_id: str, session: Session
    ) -> None:
        with pytest.raises(InvalidId):
            recorder.record(
                session.id, session.id, "tic-tac-toe", "v1.0.1", self.LAST_WEEK
            )
        with pytest.raises(InvalidId):
            recorder.record(run_id, run_id, "tic-tac-toe", "v1.0.1", self.LAST_WEEK)

        assert not Run.objects.exists()
