from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from pytest_django import DjangoAssertNumQueries

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.players.models import Player
from conduit.reports.services import PlayerReport
from conduit.runs.models import Run
from conduit.runs.services import RunPeriod


@pytest.mark.django_db
class TestPlayerReport:
    HALF_SIX = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)
    MUCH_LATER = HALF_SIX + timedelta(days=30)
    ALL_TIME = RunPeriod(UTC, None, None)

    @classmethod
    def played(
        cls, session: Session, game: str = "tic-tac-toe", at: datetime | None = None
    ) -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.0.1",
            started_at=at or cls.HALF_SIX,
        )

    @staticmethod
    def happened(run: Run, seq: int, kind: str, seconds: int = 0, **data: Any) -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=run.started_at + timedelta(seconds=seconds),
            type=kind,
            data=data,
        )

    @classmethod
    def answered(cls, run: Run, seq: int, picked: Any = "56", **changes: Any) -> Event:
        answer = {
            "skill": "math.multiply",
            "question": "7 × 8",
            "correct": "56",
            "picked": picked,
            "attempt": 1,
            "ms": 4000,
            **changes,
        }
        return cls.happened(run, seq, "answer", **answer)

    @classmethod
    def report_on(cls, player: Player) -> PlayerReport:
        return PlayerReport(player, cls.ALL_TIME, now=cls.MUCH_LATER)

    def test_a_player_who_hasnt_played_has_an_empty_report(
        self, player: Player
    ) -> None:
        report = self.report_on(player)

        assert (report.runs, report.seconds) == (0, 0)
        assert (report.games, report.skills) == ([], [])

    def test_adds_up_runs_and_time_across_games(self, session: Session) -> None:
        self.happened(self.played(session), 1, "finish", seconds=60)
        self.happened(self.played(session), 1, "finish", seconds=30)
        self.happened(self.played(session, "escape-moria"), 1, "level", seconds=600)

        report = self.report_on(session.player)

        assert (report.runs, report.seconds) == (3, 690)

    def test_gives_each_game_its_own_entry_in_order_of_name(
        self, session: Session
    ) -> None:
        self.happened(self.played(session), 1, "finish", seconds=60, outcome="won")
        self.happened(self.played(session), 1, "finish", seconds=30, outcome="lost")
        self.happened(self.played(session, "escape-moria"), 1, "level", seconds=600)

        moria, tic_tac_toe = self.report_on(session.player).games

        assert (moria.game, moria.runs, moria.seconds) == ("escape-moria", 1, 600)
        assert (tic_tac_toe.game, tic_tac_toe.runs) == ("tic-tac-toe", 2)
        assert (tic_tac_toe.won, tic_tac_toe.lost) == (1, 1)

    def test_works_out_each_runs_state_as_of_the_moment_it_is_asked(
        self, session: Session
    ) -> None:
        self.happened(self.played(session), 1, "level")

        just_then = PlayerReport(
            session.player, self.ALL_TIME, now=self.HALF_SIX + timedelta(minutes=5)
        )

        assert just_then.games[0].abandoned == 0
        assert self.report_on(session.player).games[0].abandoned == 1

    def test_a_run_with_a_seq_missing_is_incomplete_and_not_won(
        self, session: Session
    ) -> None:
        run = self.played(session)
        self.happened(run, 1, "level")
        self.happened(run, 3, "finish", outcome="won", score=50)

        game = self.report_on(session.player).games[0]

        assert (game.incomplete, game.won, game.best_score) == (1, 0, None)

    def test_reports_only_the_players_own_runs(
        self, session: Session, device: Device
    ) -> None:
        sibling = Player.objects.create(group=session.player.group, nickname="Vega")
        siblings_session = Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=device,
            player=sibling,
            started_at=self.HALF_SIX,
        )
        self.answered(self.played(siblings_session), 1)
        self.played(session)

        report = self.report_on(session.player)

        assert (report.runs, report.skills) == (1, [])

    def test_reports_only_the_runs_that_started_in_the_period(
        self, session: Session
    ) -> None:
        self.answered(self.played(session, at=self.HALF_SIX - timedelta(days=1)), 1)
        self.played(session, "escape-moria")
        period = RunPeriod(UTC, date(2026, 12, 17), date(2026, 12, 17))

        report = PlayerReport(session.player, period, now=self.MUCH_LATER)

        assert [game.game for game in report.games] == ["escape-moria"]
        assert report.skills == []

    def test_a_run_counts_on_the_day_it_started_however_late_its_events_are(
        self, session: Session
    ) -> None:
        run = self.played(session)
        self.answered(run, 1, seconds=3 * 24 * 60 * 60)
        period = RunPeriod(UTC, date(2026, 12, 17), date(2026, 12, 17))

        report = PlayerReport(session.player, period, now=self.MUCH_LATER)

        assert (report.runs, report.skills[0].answers) == (1, 1)

    def test_gives_each_skill_its_own_entry_in_order_of_name(
        self, session: Session
    ) -> None:
        run = self.played(session)
        self.answered(run, 1, skill="math.multiply")
        self.answered(run, 2, skill="math.add")
        self.answered(run, 3, skill="math.multiply", picked="54")

        add, multiply = self.report_on(session.player).skills

        assert (add.skill, add.answers, add.percent_correct) == ("math.add", 1, 100)
        assert (multiply.skill, multiply.answers) == ("math.multiply", 2)
        assert multiply.percent_correct == 50

    def test_a_skill_gathers_its_answers_from_every_game(
        self, session: Session
    ) -> None:
        self.answered(self.played(session, "number-run"), 1)
        self.answered(self.played(session, "times-tables"), 1)

        (multiply,) = self.report_on(session.player).skills

        assert multiply.answers == 2

    def test_counts_first_tries_only(self, session: Session) -> None:
        run = self.played(session)
        self.answered(run, 1, picked="54")
        self.answered(run, 2, attempt=2)
        self.answered(run, 3, attempt=3)

        (multiply,) = self.report_on(session.player).skills

        assert (multiply.answers, multiply.percent_correct) == (1, 0)

    def test_leaves_out_an_answer_it_cant_judge(self, session: Session) -> None:
        run = self.played(session)
        self.answered(run, 1)
        self.answered(run, 2, correct=None)
        self.answered(run, 3, skill=None)
        self.happened(run, 4, "answer")

        (multiply,) = self.report_on(session.player).skills

        assert multiply.answers == 1

    def test_only_an_answer_is_counted_towards_a_skill(self, session: Session) -> None:
        run = self.played(session)
        self.happened(
            run, 1, "hint", skill="math.multiply", correct="56", picked="56", attempt=1
        )

        assert self.report_on(session.player).skills == []

    def test_answers_count_whether_or_not_the_run_was_finished(
        self, session: Session
    ) -> None:
        abandoned = self.played(session)
        self.answered(abandoned, 1)
        incomplete = self.played(session)
        self.answered(incomplete, 2)

        (multiply,) = self.report_on(session.player).skills

        assert multiply.answers == 2

    def test_a_game_just_for_fun_adds_no_skills(self, session: Session) -> None:
        self.happened(self.played(session), 1, "finish", outcome="won")

        assert self.report_on(session.player).skills == []

    def test_reads_everything_in_two_queries_however_much_was_played(
        self, session: Session, django_assert_num_queries: DjangoAssertNumQueries
    ) -> None:
        for _ in range(5):
            run = self.played(session)
            self.answered(run, 1)
            self.happened(run, 2, "finish", outcome="won")
        report = self.report_on(session.player)

        with django_assert_num_queries(2):
            assert (report.runs, len(report.games), len(report.skills)) == (5, 1, 1)
            assert report.seconds == 0
