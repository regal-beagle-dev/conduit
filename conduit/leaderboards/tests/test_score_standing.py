from datetime import UTC, datetime, timedelta

from conduit.events.services import FinishReading
from conduit.leaderboards.services import ScoreStanding
from conduit.players.models import Player


class TestScoreStanding:
    QUARTER_TO_SEVEN = datetime(2026, 12, 17, 18, 44, 0, tzinfo=UTC)
    LATER = QUARTER_TO_SEVEN + timedelta(hours=1)

    @staticmethod
    def standing() -> ScoreStanding:
        return ScoreStanding(Player(nickname="Comet"))

    @staticmethod
    def scored(score: object) -> FinishReading:
        return FinishReading({"outcome": "won", "score": score})

    def test_a_player_isnt_placed_before_they_score(self) -> None:
        standing = self.standing()

        assert not standing.is_placed
        assert (standing.value, standing.at) == (None, None)

    def test_a_score_places_the_player_with_when_it_was_set(self) -> None:
        standing = self.standing()

        standing.count(self.scored(1200), self.QUARTER_TO_SEVEN)

        assert standing.is_placed
        assert (standing.value, standing.at) == (1200, self.QUARTER_TO_SEVEN)

    def test_keeps_the_players_best_score_and_when_they_set_it(self) -> None:
        standing = self.standing()

        standing.count(self.scored(900), self.QUARTER_TO_SEVEN)
        standing.count(self.scored(1200), self.LATER)

        assert (standing.value, standing.at) == (1200, self.LATER)

    def test_a_lower_score_afterwards_changes_nothing(self) -> None:
        standing = self.standing()

        standing.count(self.scored(1200), self.QUARTER_TO_SEVEN)
        standing.count(self.scored(900), self.LATER)

        assert (standing.value, standing.at) == (1200, self.QUARTER_TO_SEVEN)

    def test_the_same_best_twice_keeps_the_first_time_it_was_set(self) -> None:
        in_order, out_of_order = self.standing(), self.standing()

        in_order.count(self.scored(1200), self.QUARTER_TO_SEVEN)
        in_order.count(self.scored(1200), self.LATER)
        out_of_order.count(self.scored(1200), self.LATER)
        out_of_order.count(self.scored(1200), self.QUARTER_TO_SEVEN)

        assert in_order.at == self.QUARTER_TO_SEVEN
        assert out_of_order.at == self.QUARTER_TO_SEVEN

    def test_a_finish_with_no_score_doesnt_place_the_player(self) -> None:
        standing = self.standing()

        standing.count(FinishReading({"outcome": "won"}), self.QUARTER_TO_SEVEN)
        standing.count(self.scored("1200"), self.QUARTER_TO_SEVEN)

        assert not standing.is_placed

    def test_a_finish_with_no_score_leaves_the_best_alone(self) -> None:
        standing = self.standing()

        standing.count(self.scored(1200), self.QUARTER_TO_SEVEN)
        standing.count(FinishReading({"outcome": "won"}), self.LATER)

        assert (standing.value, standing.at) == (1200, self.QUARTER_TO_SEVEN)

    def test_a_score_of_zero_places_the_player_and_beats_one_below_it(self) -> None:
        standing = self.standing()

        standing.count(self.scored(0), self.QUARTER_TO_SEVEN)
        standing.count(self.scored(-5), self.LATER)

        assert standing.is_placed
        assert (standing.value, standing.at) == (0, self.QUARTER_TO_SEVEN)

    def test_a_score_below_zero_can_be_beaten_by_zero(self) -> None:
        standing = self.standing()

        standing.count(self.scored(-5), self.QUARTER_TO_SEVEN)
        standing.count(self.scored(0), self.LATER)

        assert (standing.value, standing.at) == (0, self.LATER)

    def test_ignores_wins_and_stats(self) -> None:
        standing = self.standing()

        standing.count(
            FinishReading({"outcome": "won", "stats": {"score": 99, "goblins": 12}}),
            self.QUARTER_TO_SEVEN,
        )

        assert not standing.is_placed
