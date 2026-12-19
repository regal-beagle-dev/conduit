from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.events.models import Event
from conduit.reports.api.schemas import ReportSchemaOutbound
from conduit.reports.services import PlayerReport
from conduit.runs.models import Run
from conduit.runs.services import RunPeriod


@pytest.mark.django_db
class TestReportSchemaOutbound:
    HALF_SIX = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)

    @classmethod
    def played(cls, session: Session, game: str) -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.0.1",
            started_at=cls.HALF_SIX,
        )

    @staticmethod
    def happened(run: Run, seq: int, kind: str, seconds: int, **data: Any) -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=run.started_at + timedelta(seconds=seconds),
            type=kind,
            data=data,
        )

    @classmethod
    def report_on(cls, session: Session) -> dict[str, Any]:
        report = PlayerReport(session.player, RunPeriod(UTC, None, None))
        return ReportSchemaOutbound.from_orm(report).model_dump()

    def test_is_the_contracts_shape(self, session: Session) -> None:
        run = self.played(session, "times-tables")
        answer = {"skill": "math.multiply", "question": "7 × 8", "correct": "56"}
        self.happened(run, 1, "answer", 10, **answer, picked="54", attempt=1, ms=4210)
        self.happened(run, 2, "answer", 20, **answer, picked="56", attempt=1, ms=3900)
        self.happened(run, 3, "finish", 95, outcome="won", score=1200)

        assert self.report_on(session) == {
            "runs": 1,
            "seconds": 95,
            "games": [
                {
                    "game": "times-tables",
                    "runs": 1,
                    "seconds": 95,
                    "won": 1,
                    "lost": 0,
                    "tied": 0,
                    "completed": 0,
                    "incomplete": 0,
                    "abandoned": 0,
                    "bestScore": 1200,
                }
            ],
            "skills": [
                {
                    "skill": "math.multiply",
                    "answers": 2,
                    "percentCorrect": 50,
                    "medianMs": 3900,
                    "missed": [{"question": "7 × 8", "times": 1, "mostPicked": "54"}],
                }
            ],
        }

    def test_a_game_with_no_score_has_a_null_best_score(self, session: Session) -> None:
        self.happened(self.played(session, "tic-tac-toe"), 1, "finish", 60)

        assert self.report_on(session)["games"][0]["bestScore"] is None

    def test_a_skill_never_answered_right_has_a_null_median(
        self, session: Session
    ) -> None:
        run = self.played(session, "times-tables")
        answer = {"skill": "math.multiply", "question": "7 × 8", "correct": "56"}
        self.happened(run, 1, "answer", 10, **answer, picked=None, attempt=1)

        (skill,) = self.report_on(session)["skills"]

        assert skill["medianMs"] is None
        assert skill["missed"] == [
            {"question": "7 × 8", "times": 1, "mostPicked": None}
        ]

    def test_a_player_who_hasnt_played_gets_the_same_shape_with_nothing_in_it(
        self, session: Session
    ) -> None:
        assert self.report_on(session) == {
            "runs": 0,
            "seconds": 0,
            "games": [],
            "skills": [],
        }
