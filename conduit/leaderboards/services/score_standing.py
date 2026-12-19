from conduit.events.services import FinishReading
from conduit.leaderboards.services.best_standing import BestStanding


class ScoreStanding(BestStanding):
    def worth(self, finish: FinishReading) -> int | None:
        return finish.score
