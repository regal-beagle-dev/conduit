from abc import abstractmethod
from datetime import datetime

from conduit.events.services import FinishReading
from conduit.leaderboards.services.standing import Standing


class BestStanding(Standing):
    def count(self, finish: FinishReading, at: datetime) -> None:
        worth = self.worth(finish)
        if worth is None:
            return
        is_better = self.value is None or worth > self.value
        if is_better or (worth == self.value and at < self.at):
            self.value, self.at = worth, at

    @abstractmethod
    def worth(self, finish: FinishReading) -> int | None: ...
