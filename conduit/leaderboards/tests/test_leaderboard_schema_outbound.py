from datetime import UTC, datetime
from typing import Any

import pytest

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.events.models import Event
from conduit.leaderboards.api.schemas import LeaderboardSchemaOutbound
from conduit.leaderboards.services import Leaderboard, LeaderboardBy
from conduit.players.models import Player
from conduit.runs.models import Run
from conduit.runs.services import RunPeriod


@pytest.mark.django_db
class TestLeaderboardSchemaOutbound:
    HALF_SIX = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)

    @classmethod
    def finished(cls, session: Session, at: datetime, score: int) -> Event:
        run = Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game="tic-tac-toe",
            version="v1.0.1",
            started_at=cls.HALF_SIX,
        )
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=1,
            at=at,
            type="finish",
            data={"outcome": "won", "score": score},
        )

    @staticmethod
    def board_for(session: Session) -> dict[str, Any]:
        board = Leaderboard(
            "tic-tac-toe",
            Player.objects.filter(group=session.player.group),
            LeaderboardBy("score"),
            RunPeriod(None, None),
        )
        return LeaderboardSchemaOutbound.from_orm(board).model_dump()

    def test_is_the_contracts_shape(self, session: Session) -> None:
        self.finished(session, datetime(2026, 12, 17, 18, 44, 0, tzinfo=UTC), 1200)

        assert self.board_for(session) == {
            "leaders": [
                {
                    "player": {
                        "id": session.player_id,
                        "nickname": "Comet",
                        "avatar": {},
                        "timeZone": "UTC",
                        "points": 0,
                    },
                    "value": 1200,
                    "at": "2026-12-17T18:44:00Z",
                }
            ]
        }

    def test_writes_at_in_utc_to_the_second(self, session: Session) -> None:
        with_a_fraction = datetime.fromisoformat("2026-12-17T20:44:00.250+02:00")
        self.finished(session, with_a_fraction, 1200)

        assert self.board_for(session)["leaders"][0]["at"] == "2026-12-17T18:44:00Z"

    def test_a_board_with_nobody_on_it_is_an_empty_list(self, session: Session) -> None:
        assert self.board_for(session) == {"leaders": []}
