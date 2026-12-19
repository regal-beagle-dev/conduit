from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from conduit.events.models import Event
from conduit.events.services import RunState
from conduit.reports.services import GameTally
from conduit.runs.models import Run


class TestGameTally:
    HALF_SIX = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)
    ENDINGS = ("won", "lost", "tied", "completed", "incomplete", "abandoned")

    @classmethod
    def run(cls) -> Run:
        return Run(game="tic-tac-toe", started_at=cls.HALF_SIX)

    @classmethod
    def event(
        cls, seq: int, seconds: float = 0, kind: str = "level", **data: Any
    ) -> Event:
        at = cls.HALF_SIX + timedelta(seconds=seconds)
        return Event(seq=seq, at=at, type=kind, data=data)

    @classmethod
    def finish(cls, seq: int = 1, **data: Any) -> Event:
        return cls.event(seq, kind="finish", **data)

    @classmethod
    def tally_of_complete_runs(cls, *finishes: Event) -> GameTally:
        tally = GameTally("tic-tac-toe")
        for finish in finishes:
            tally.add(cls.run(), [finish], RunState.COMPLETE)
        return tally

    @classmethod
    def endings_of(cls, tally: GameTally) -> dict[str, int]:
        return {name: getattr(tally, name) for name in cls.ENDINGS}

    def test_starts_with_nothing_played(self) -> None:
        tally = GameTally("tic-tac-toe")

        assert tally.game == "tic-tac-toe"
        assert (tally.runs, tally.seconds, tally.best_score) == (0, 0, None)

    def test_counts_every_run_whatever_its_state(self) -> None:
        tally = GameTally("tic-tac-toe")

        for state in RunState:
            tally.add(self.run(), [self.finish()], state)

        assert tally.runs == len(RunState)

    def test_a_run_lasts_from_its_start_to_its_last_event(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.event(1, 30), self.event(2, 95)], RunState.PLAYING)

        assert tally.seconds == 95

    def test_the_last_event_is_the_latest_one_not_the_highest_seq(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.event(1, 95), self.event(2, 30)], RunState.PLAYING)

        assert tally.seconds == 95

    def test_part_of_a_second_isnt_counted(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.event(1, 90.9)], RunState.PLAYING)

        assert tally.seconds == 90

    def test_a_run_with_no_events_adds_no_time(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [], RunState.ABANDONED)

        assert (tally.runs, tally.seconds) == (1, 0)

    def test_events_from_before_the_start_add_no_time(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.event(1, -600)], RunState.PLAYING)

        assert tally.seconds == 0

    def test_time_adds_up_across_runs(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.event(1, 60)], RunState.PLAYING)
        tally.add(self.run(), [self.event(1, 45)], RunState.PLAYING)

        assert tally.seconds == 105

    @pytest.mark.parametrize("outcome", ["won", "lost", "tied", "completed"])
    def test_a_complete_run_is_counted_under_its_outcome(self, outcome: str) -> None:
        tally = self.tally_of_complete_runs(self.finish(outcome=outcome))

        assert self.endings_of(tally) == {**dict.fromkeys(self.ENDINGS, 0), outcome: 1}

    def test_a_complete_run_with_an_outcome_nobody_knows_is_only_a_run(self) -> None:
        tally = self.tally_of_complete_runs(self.finish(outcome="drew"))

        assert tally.runs == 1
        assert self.endings_of(tally) == dict.fromkeys(self.ENDINGS, 0)

    def test_an_incomplete_run_is_incomplete_and_never_won(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.finish(3, outcome="won")], RunState.INCOMPLETE)

        assert (tally.incomplete, tally.won) == (1, 0)

    def test_an_abandoned_run_is_counted_as_abandoned(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.event(1)], RunState.ABANDONED)

        assert (tally.abandoned, tally.incomplete) == (1, 0)

    def test_a_run_still_being_played_is_only_a_run(self) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.event(1)], RunState.PLAYING)

        assert tally.runs == 1
        assert self.endings_of(tally) == dict.fromkeys(self.ENDINGS, 0)

    def test_the_best_score_is_the_highest_of_the_complete_runs(self) -> None:
        tally = self.tally_of_complete_runs(
            self.finish(score=900), self.finish(score=1200), self.finish(score=40)
        )

        assert tally.best_score == 1200

    def test_there_is_no_best_score_when_no_run_had_one(self) -> None:
        tally = self.tally_of_complete_runs(self.finish(outcome="won"))

        assert tally.best_score is None

    def test_a_score_of_zero_beats_a_score_below_it(self) -> None:
        assert (
            self.tally_of_complete_runs(
                self.finish(score=0), self.finish(score=-5)
            ).best_score
            == 0
        )
        assert (
            self.tally_of_complete_runs(
                self.finish(score=-5), self.finish(score=0)
            ).best_score
            == 0
        )

    def test_a_score_below_zero_can_be_the_best(self) -> None:
        tally = self.tally_of_complete_runs(self.finish(score=-5), self.finish())

        assert tally.best_score == -5

    @pytest.mark.parametrize(
        "state", [RunState.INCOMPLETE, RunState.ABANDONED, RunState.PLAYING]
    )
    def test_only_a_complete_run_can_set_the_best_score(self, state: RunState) -> None:
        tally = GameTally("tic-tac-toe")

        tally.add(self.run(), [self.finish(2, score=9999)], state)

        assert tally.best_score is None

    def test_a_run_with_two_finishes_ends_at_the_first(self) -> None:
        tally = GameTally("tic-tac-toe")
        later = self.finish(2, outcome="lost", score=10)
        first = self.finish(1, outcome="won", score=7)

        tally.add(self.run(), [later, first], RunState.COMPLETE)

        assert (tally.won, tally.lost, tally.best_score) == (1, 0, 7)
