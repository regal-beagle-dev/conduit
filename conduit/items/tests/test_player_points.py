from datetime import UTC, datetime
from typing import Any

import pytest

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.items.models import Purchase
from conduit.items.services import PlayerPoints
from conduit.players.models import Player
from conduit.runs.models import Run


@pytest.mark.django_db
class TestPlayerPoints:
    HALF_SIX = datetime(2026, 12, 27, 18, 30, 0, tzinfo=UTC)

    @classmethod
    def played(cls, session: Session, game: str = "catch-the-answer") -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.1.0",
            started_at=cls.HALF_SIX,
        )

    @classmethod
    def happened(cls, run: Run, seq: int, kind: str, **data: Any) -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=cls.HALF_SIX,
            type=kind,
            data=data,
        )

    def test_a_player_who_hasnt_played_has_no_points(self, player: Player) -> None:
        points = PlayerPoints(player)

        assert (points.earned(), points.spent(), points.left()) == (0, 0, 0)

    def test_adds_up_every_points_event_in_every_run_of_theirs(
        self, session: Session
    ) -> None:
        first = self.played(session)
        self.happened(first, 1, "points", points=2, **{"for": "Right first time"})
        self.happened(first, 2, "points", points=1)
        second = self.played(session, "tic-tac-toe")
        self.happened(second, 1, "points", points=5, **{"for": "Won"})

        assert PlayerPoints(session.player).earned() == 8

    def test_points_count_whatever_becomes_of_their_run(self, session: Session) -> None:
        with_a_gap = self.played(session)
        self.happened(with_a_gap, 4, "points", points=2)

        assert PlayerPoints(session.player).earned() == 2

    @pytest.mark.parametrize("points", [0, -3, 101, 2.5, "5", True, None])
    def test_points_that_arent_a_whole_number_from_1_to_100_count_for_nothing(
        self, session: Session, points: object
    ) -> None:
        run = self.played(session)
        self.happened(run, 1, "points", points=points)
        self.happened(run, 2, "points", points=2)

        assert PlayerPoints(session.player).earned() == 2
        assert Event.objects.count() == 2

    def test_only_points_events_pay(self, session: Session) -> None:
        run = self.played(session)
        self.happened(run, 1, "answer", points=50, picked="56", correct="56")
        self.happened(run, 2, "finish", points=50, outcome="won")

        assert PlayerPoints(session.player).earned() == 0

    def test_what_was_spent_comes_off_what_is_left(self, session: Session) -> None:
        run = self.played(session)
        for seq in range(1, 61):
            self.happened(run, seq, "points", points=2)
        Purchase.objects.create(player=session.player, item="head.cap", cost=20)
        Purchase.objects.create(player=session.player, item="waist.belt", cost=30)

        points = PlayerPoints(session.player)

        assert (points.earned(), points.spent(), points.left()) == (120, 50, 70)

    def test_counts_only_this_players_points_and_purchases(
        self, session: Session, device: Device
    ) -> None:
        sibling = Player.objects.create(group=session.player.group, nickname="Vega")
        theirs = Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=device,
            player=sibling,
            started_at=self.HALF_SIX,
        )
        self.happened(self.played(theirs), 1, "points", points=40)
        Purchase.objects.create(player=sibling, item="head.cap", cost=20)
        self.happened(self.played(session), 1, "points", points=3)

        assert PlayerPoints(session.player).left() == 3
        assert PlayerPoints(sibling).left() == 20
