from datetime import datetime

from conduit.events.services import FinishReading
from conduit.leaderboards.services.standing import Standing


class WinsStanding(Standing):
    def count(self, finish: FinishReading, at: datetime) -> None:
        if not finish.was_won:
            return
        self.value = (self.value or 0) + 1
        self.at = max(at, self.at or at)
