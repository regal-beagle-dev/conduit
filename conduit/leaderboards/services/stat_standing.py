from conduit.events.services import FinishReading
from conduit.leaderboards.services.best_standing import BestStanding
from conduit.players.models import Player


class StatStanding(BestStanding):
    def __init__(self, player: Player, stat: str) -> None:
        super().__init__(player)
        self.stat = stat

    def worth(self, finish: FinishReading) -> int | None:
        return finish.stat(self.stat)
