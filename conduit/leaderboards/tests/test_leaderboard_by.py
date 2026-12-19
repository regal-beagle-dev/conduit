import pytest

from conduit.core.errors import ApiError
from conduit.leaderboards.services import (
    LeaderboardBy,
    ScoreStanding,
    StatStanding,
    WinsStanding,
)
from conduit.players.models import Player


class TestLeaderboardBy:
    COMET = Player(nickname="Comet")

    def test_score_ranks_players_by_their_best_score(self) -> None:
        standing = LeaderboardBy("score").standing_for(self.COMET)

        assert type(standing) is ScoreStanding
        assert standing.player is self.COMET

    def test_wins_ranks_players_by_how_many_they_won(self) -> None:
        standing = LeaderboardBy("wins").standing_for(self.COMET)

        assert type(standing) is WinsStanding
        assert standing.player is self.COMET

    def test_a_stat_ranks_players_by_their_best_of_that_stat(self) -> None:
        standing = LeaderboardBy("stats.goblins").standing_for(self.COMET)

        assert type(standing) is StatStanding
        assert (standing.player, standing.stat) == (self.COMET, "goblins")

    @pytest.mark.parametrize("name", ["goblins.slain", "Goblins Slain", "score", "7"])
    def test_a_stat_can_have_any_name_a_game_gave_it(self, name: str) -> None:
        standing = LeaderboardBy(f"stats.{name}").standing_for(self.COMET)

        assert standing.stat == name

    def test_gives_every_player_a_standing_of_their_own(self) -> None:
        by = LeaderboardBy("score")

        assert by.standing_for(self.COMET) is not by.standing_for(self.COMET)

    @pytest.mark.parametrize(
        "unknown",
        [
            "",
            "points",
            "Score",
            "score ",
            "scores",
            "win",
            "stats",
            "stats.",
            "stats. ",
            "stat.goblins",
            "goblins",
            "best.stats.goblins",
            "xstats.goblins",
        ],
    )
    def test_anything_else_is_refused_with_what_it_can_be(self, unknown: str) -> None:
        with pytest.raises(ApiError) as refusal:
            LeaderboardBy(unknown)

        assert (refusal.value.status, refusal.value.message) == (
            422,
            LeaderboardBy.UNKNOWN,
        )
