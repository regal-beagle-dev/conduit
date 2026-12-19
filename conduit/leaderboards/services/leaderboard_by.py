from conduit.core.errors import ApiError
from conduit.leaderboards.services.score_standing import ScoreStanding
from conduit.leaderboards.services.standing import Standing
from conduit.leaderboards.services.stat_standing import StatStanding
from conduit.leaderboards.services.wins_standing import WinsStanding
from conduit.players.models import Player


class LeaderboardBy:
    SCORE = "score"
    WINS = "wins"
    A_STAT = "stats."
    UNKNOWN = "by must be score, wins or stats.<name>, such as stats.goblins"

    def __init__(self, text: str) -> None:
        self.text = text
        self.stat = text.removeprefix(self.A_STAT) if self._names_a_stat else None
        if text not in (self.SCORE, self.WINS) and self.stat is None:
            raise ApiError(422, self.UNKNOWN)

    def standing_for(self, player: Player) -> Standing:
        if self.text == self.SCORE:
            return ScoreStanding(player)
        if self.text == self.WINS:
            return WinsStanding(player)
        return StatStanding(player, self.stat)

    @property
    def _names_a_stat(self) -> bool:
        named = self.text.removeprefix(self.A_STAT)
        return self.text.startswith(self.A_STAT) and bool(named.strip())
