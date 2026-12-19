from datetime import UTC, datetime, timedelta

import pytest

from conduit.events.services import FinishReading
from conduit.leaderboards.services import WinsStanding
from conduit.players.models import Player


class TestWinsStanding:
    QUARTER_TO_SEVEN = datetime(2026, 12, 17, 18, 44, 0, tzinfo=UTC)
    LATER = QUARTER_TO_SEVEN + timedelta(hours=1)
    WON = FinishReading({"outcome": "won", "score": 40})

    @staticmethod
    def standing() -> WinsStanding:
        return WinsStanding(Player(nickname="Comet"))

    def test_a_player_isnt_placed_before_they_win(self) -> None:
        assert not self.standing().is_placed

    def test_a_win_places_the_player_with_one(self) -> None:
        standing = self.standing()

        standing.count(self.WON, self.QUARTER_TO_SEVEN)

        assert standing.is_placed
        assert (standing.value, standing.at) == (1, self.QUARTER_TO_SEVEN)

    def test_counts_every_win(self) -> None:
        standing = self.standing()

        for hours in range(3):
            standing.count(self.WON, self.QUARTER_TO_SEVEN + timedelta(hours=hours))

        assert standing.value == 3

    @pytest.mark.parametrize("outcome", ["lost", "tied", "completed", "drew", None])
    def test_only_a_win_counts(self, outcome: object) -> None:
        standing = self.standing()

        standing.count(FinishReading({"outcome": outcome}), self.QUARTER_TO_SEVEN)

        assert not standing.is_placed

    def test_is_as_of_the_latest_win_whatever_order_they_are_counted_in(self) -> None:
        in_order, out_of_order = self.standing(), self.standing()

        in_order.count(self.WON, self.QUARTER_TO_SEVEN)
        in_order.count(self.WON, self.LATER)
        out_of_order.count(self.WON, self.LATER)
        out_of_order.count(self.WON, self.QUARTER_TO_SEVEN)

        assert (in_order.value, in_order.at) == (2, self.LATER)
        assert (out_of_order.value, out_of_order.at) == (2, self.LATER)

    def test_a_loss_after_a_win_changes_nothing(self) -> None:
        standing = self.standing()

        standing.count(self.WON, self.QUARTER_TO_SEVEN)
        standing.count(FinishReading({"outcome": "lost"}), self.LATER)

        assert (standing.value, standing.at) == (1, self.QUARTER_TO_SEVEN)
