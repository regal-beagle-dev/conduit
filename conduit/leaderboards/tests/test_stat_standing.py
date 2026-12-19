from datetime import UTC, datetime, timedelta

from conduit.events.services import FinishReading
from conduit.leaderboards.services import StatStanding
from conduit.players.models import Player


class TestStatStanding:
    QUARTER_TO_SEVEN = datetime(2026, 12, 17, 18, 44, 0, tzinfo=UTC)
    LATER = QUARTER_TO_SEVEN + timedelta(hours=1)

    @staticmethod
    def standing(stat: str = "goblins") -> StatStanding:
        return StatStanding(Player(nickname="Comet"), stat)

    @staticmethod
    def finished_with(**stats: object) -> FinishReading:
        return FinishReading({"outcome": "lost", "score": 40, "stats": stats})

    def test_places_the_player_by_the_stat_it_was_given(self) -> None:
        standing = self.standing("goblins")

        standing.count(self.finished_with(goblins=12, keys=3), self.QUARTER_TO_SEVEN)

        assert (standing.value, standing.at) == (12, self.QUARTER_TO_SEVEN)

    def test_another_stat_gives_another_standing_from_the_same_finish(self) -> None:
        standing = self.standing("keys")

        standing.count(self.finished_with(goblins=12, keys=3), self.QUARTER_TO_SEVEN)

        assert standing.value == 3

    def test_keeps_the_players_best_and_when_they_set_it(self) -> None:
        standing = self.standing()

        standing.count(self.finished_with(goblins=12), self.QUARTER_TO_SEVEN)
        standing.count(self.finished_with(goblins=30), self.LATER)
        standing.count(self.finished_with(goblins=7), self.LATER + timedelta(hours=1))

        assert (standing.value, standing.at) == (30, self.LATER)

    def test_a_finish_without_the_stat_doesnt_place_the_player(self) -> None:
        standing = self.standing()

        standing.count(self.finished_with(keys=3), self.QUARTER_TO_SEVEN)
        standing.count(FinishReading({"score": 40}), self.QUARTER_TO_SEVEN)
        standing.count(self.finished_with(goblins="12"), self.QUARTER_TO_SEVEN)

        assert not standing.is_placed

    def test_the_score_is_not_a_stat(self) -> None:
        standing = self.standing("score")

        standing.count(self.finished_with(goblins=12), self.QUARTER_TO_SEVEN)

        assert not standing.is_placed
