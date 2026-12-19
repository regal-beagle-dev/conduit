from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from pytest_django import DjangoAssertNumQueries

from conduit.core.errors import ApiError
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.slugs import GameSlug
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.groups.models import Group
from conduit.leaderboards.services import Leaderboard, LeaderboardBy
from conduit.players.models import Player
from conduit.runs.models import Run
from conduit.runs.services import RunPeriod


@pytest.mark.django_db
class TestLeaderboard:
    HALF_SIX = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)
    THE_17TH = date(2026, 12, 17)

    @pytest.fixture
    def joined(self, group: Group, device: Device) -> Any:
        def add(nickname: str, time_zone: str = "UTC") -> Session:
            player = Player.objects.create(
                group=group, nickname=nickname, time_zone=time_zone
            )
            return Session.objects.create(
                id=PrefixedId.generate(IdPrefix.SESSION),
                device=device,
                player=player,
                started_at=self.HALF_SIX,
            )

        return add

    @classmethod
    def played(
        cls, session: Session, at: datetime | None = None, game: str = "tic-tac-toe"
    ) -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.0.1",
            started_at=at or cls.HALF_SIX,
        )

    @staticmethod
    def happened(run: Run, seq: int, kind: str, minutes: int = 0, **data: Any) -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=run.started_at + timedelta(minutes=minutes),
            type=kind,
            data=data,
        )

    @classmethod
    def finished(
        cls,
        session: Session,
        minutes: int = 14,
        at: datetime | None = None,
        game: str = "tic-tac-toe",
        **finish: Any,
    ) -> Event:
        return cls.happened(
            cls.played(session, at, game), 1, "finish", minutes, **finish
        )

    @classmethod
    def board(
        cls,
        group: Group,
        by: str = "score",
        first_day: date | None = None,
        last_day: date | None = None,
        game: str = "tic-tac-toe",
    ) -> Leaderboard:
        return Leaderboard(
            game,
            Player.objects.filter(group=group).order_by("created_at"),
            LeaderboardBy(by),
            RunPeriod(first_day, last_day),
        )

    @classmethod
    def placings(cls, board: Leaderboard) -> list[tuple[str, int]]:
        return [(leader.player.nickname, leader.value) for leader in board.leaders]

    def test_a_game_nobody_has_played_has_no_leaders(self, group: Group) -> None:
        assert self.board(group).leaders == []

    def test_lists_each_player_once_with_their_best_score_best_first(
        self, group: Group, joined: Any
    ) -> None:
        comet, vega = joined("Comet"), joined("Vega")
        self.finished(comet, score=900)
        self.finished(vega, score=1000)
        self.finished(comet, score=1200)
        self.finished(vega, score=300)

        assert self.placings(self.board(group)) == [("Comet", 1200), ("Vega", 1000)]

    def test_a_leader_is_as_of_when_their_best_run_finished(
        self, group: Group, joined: Any
    ) -> None:
        comet = joined("Comet")
        self.finished(comet, minutes=5, score=900)
        best = self.finished(comet, minutes=14, score=1200)

        (leader,) = self.board(group).leaders

        assert leader.at == best.at == self.HALF_SIX + timedelta(minutes=14)

    def test_by_wins_counts_how_many_each_player_won(
        self, group: Group, joined: Any
    ) -> None:
        comet, vega = joined("Comet"), joined("Vega")
        self.finished(comet, outcome="won")
        self.finished(vega, outcome="won")
        self.finished(vega, outcome="lost")
        latest = self.finished(vega, minutes=50, outcome="won")

        board = self.board(group, by="wins")

        assert self.placings(board) == [("Vega", 2), ("Comet", 1)]
        assert board.leaders[0].at == latest.at

    def test_by_a_stat_takes_each_players_best_of_it(
        self, group: Group, joined: Any
    ) -> None:
        comet, vega = joined("Comet"), joined("Vega")
        self.finished(comet, score=9000, stats={"goblins": 3, "keys": 9})
        self.finished(vega, score=10, stats={"goblins": 12})
        self.finished(vega, score=10, stats={"goblins": 7})

        board = self.board(group, by="stats.goblins")

        assert self.placings(board) == [("Vega", 12), ("Comet", 3)]

    def test_ranks_only_the_game_asked_about(self, group: Group, joined: Any) -> None:
        comet = joined("Comet")
        self.finished(comet, score=50)
        self.finished(comet, score=9000, game="escape-moria")

        assert self.placings(self.board(group)) == [("Comet", 50)]
        assert self.placings(self.board(group, game="escape-moria")) == [
            ("Comet", 9000)
        ]

    def test_a_run_with_an_event_missing_doesnt_count(
        self, group: Group, joined: Any
    ) -> None:
        run = self.played(joined("Comet"))
        self.happened(run, 1, "level")
        self.happened(run, 3, "finish", outcome="won", score=9000)

        assert self.board(group).leaders == []
        assert self.board(group, by="wins").leaders == []

    def test_a_run_nobody_finished_doesnt_count(
        self, group: Group, joined: Any
    ) -> None:
        self.happened(self.played(joined("Comet")), 1, "level", score=9000)

        assert self.board(group).leaders == []

    def test_a_late_event_that_completes_a_run_puts_it_on_the_board(
        self, group: Group, joined: Any
    ) -> None:
        run = self.played(joined("Comet"))
        self.happened(run, 2, "finish", score=1200)
        assert self.board(group).leaders == []

        self.happened(run, 1, "level")

        assert self.placings(self.board(group)) == [("Comet", 1200)]

    def test_a_run_with_two_finishes_counts_the_first(
        self, group: Group, joined: Any
    ) -> None:
        run = self.played(joined("Comet"))
        self.happened(run, 2, "finish", minutes=9, score=9000)
        first = self.happened(run, 1, "finish", minutes=4, score=40)

        (leader,) = self.board(group).leaders

        assert (leader.value, leader.at) == (40, first.at)

    def test_a_player_with_nothing_to_show_isnt_listed(
        self, group: Group, joined: Any
    ) -> None:
        self.finished(joined("Comet"), outcome="lost")
        self.finished(joined("Vega"), outcome="won", score=5, stats={"keys": 1})
        joined("Nova")

        assert self.placings(self.board(group)) == [("Vega", 5)]
        assert self.placings(self.board(group, by="wins")) == [("Vega", 1)]
        assert self.placings(self.board(group, by="stats.keys")) == [("Vega", 1)]
        assert self.board(group, by="stats.goblins").leaders == []

    def test_players_level_on_the_same_value_are_all_listed(
        self, group: Group, joined: Any
    ) -> None:
        for nickname in ("Comet", "Vega", "Nova"):
            self.finished(joined(nickname), score=1200)

        assert set(self.placings(self.board(group))) == {
            ("Comet", 1200),
            ("Vega", 1200),
            ("Nova", 1200),
        }

    def test_lists_only_the_players_it_was_given(
        self, group: Group, joined: Any
    ) -> None:
        self.finished(joined("Comet"), score=50)
        elsewhere = Group.objects.create()
        outsider = Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=Device.objects.create(
                id=PrefixedId.generate(IdPrefix.DEVICE), group=elsewhere
            ),
            player=Player.objects.create(group=elsewhere, nickname="Vega"),
            started_at=self.HALF_SIX,
        )
        self.finished(outsider, score=9000)

        assert self.placings(self.board(group)) == [("Comet", 50)]
        assert self.placings(self.board(elsewhere)) == [("Vega", 9000)]

    def test_lists_no_more_than_the_twenty_best(
        self, group: Group, joined: Any
    ) -> None:
        for number in range(1, 23):
            self.finished(joined(f"Player {number}"), score=number)

        placings = self.placings(self.board(group))

        assert len(placings) == 20
        assert placings[0] == ("Player 22", 22)
        assert placings[-1] == ("Player 3", 3)

    def test_from_and_to_are_days_where_each_player_lives(
        self, group: Group, joined: Any
    ) -> None:
        two_in_the_morning_utc = datetime(2026, 12, 17, 2, 0, 0, tzinfo=UTC)
        in_tokyo = joined("Comet", "Asia/Tokyo")
        in_new_york = joined("Vega", "America/New_York")
        self.finished(in_tokyo, at=two_in_the_morning_utc, score=10)
        self.finished(in_new_york, at=two_in_the_morning_utc, score=20)

        on_the_17th = self.board(group, first_day=self.THE_17TH, last_day=self.THE_17TH)
        the_day_before = self.board(
            group, first_day=date(2026, 12, 16), last_day=date(2026, 12, 16)
        )

        assert self.placings(on_the_17th) == [("Comet", 10)]
        assert self.placings(the_day_before) == [("Vega", 20)]

    def test_a_run_counts_on_the_day_it_started_not_the_day_it_finished(
        self, group: Group, joined: Any
    ) -> None:
        late_on_the_17th = datetime(2026, 12, 17, 23, 50, 0, tzinfo=UTC)
        self.finished(joined("Comet"), at=late_on_the_17th, minutes=30, score=10)

        on_the_17th = self.board(group, first_day=self.THE_17TH, last_day=self.THE_17TH)
        from_the_18th = self.board(group, first_day=date(2026, 12, 18))

        assert self.placings(on_the_17th) == [("Comet", 10)]
        assert from_the_18th.leaders == []

    def test_from_alone_and_to_alone_leave_the_other_end_open(
        self, group: Group, joined: Any
    ) -> None:
        comet = joined("Comet")
        self.finished(comet, at=datetime(2026, 12, 10, tzinfo=UTC), score=10)
        self.finished(comet, at=datetime(2026, 12, 20, tzinfo=UTC), score=20)

        assert self.placings(self.board(group, first_day=self.THE_17TH)) == [
            ("Comet", 20)
        ]
        assert self.placings(self.board(group, last_day=self.THE_17TH)) == [
            ("Comet", 10)
        ]

    @pytest.mark.parametrize("game", ["Tic_Tac_Toe", "", "tic tac toe", "x" * 64])
    def test_a_game_that_isnt_named_like_a_folder_is_refused(
        self, group: Group, game: str
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            self.board(group, game=game)

        assert (refusal.value.status, refusal.value.message) == (
            422,
            GameSlug.NOT_A_SLUG,
        )

    def test_takes_three_queries_however_much_was_played(
        self,
        group: Group,
        joined: Any,
        django_assert_num_queries: DjangoAssertNumQueries,
    ) -> None:
        for number in range(6):
            session = joined(f"Player {number}")
            self.finished(session, score=number)
            self.finished(session, score=number + 10)
        board = self.board(group)

        with django_assert_num_queries(3):
            assert len(board.leaders) == 6
            assert board.leaders[0].player.nickname == "Player 5"
