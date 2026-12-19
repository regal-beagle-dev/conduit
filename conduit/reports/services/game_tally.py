from conduit.events.models import Event
from conduit.events.services import RunState
from conduit.reports.services.finish_reading import FinishReading
from conduit.runs.models import Run


class GameTally:
    def __init__(self, game: str) -> None:
        self.game = game
        self.runs = 0
        self.seconds = 0
        self.won = 0
        self.lost = 0
        self.tied = 0
        self.completed = 0
        self.incomplete = 0
        self.abandoned = 0
        self.best_score: int | None = None

    def add(self, run: Run, events: list[Event], state: RunState) -> None:
        self.runs += 1
        self.seconds += self._seconds_played(run, events)
        if state == RunState.INCOMPLETE:
            self.incomplete += 1
        elif state == RunState.ABANDONED:
            self.abandoned += 1
        elif state == RunState.COMPLETE:
            self._count_the_finish(events)

    @staticmethod
    def _seconds_played(run: Run, events: list[Event]) -> int:
        if not events:
            return 0
        last_heard = max(event.at for event in events)
        return max(0, int((last_heard - run.started_at).total_seconds()))

    def _count_the_finish(self, events: list[Event]) -> None:
        finishes = [event for event in events if event.type == Event.FINISH]
        finish = FinishReading(min(finishes, key=lambda event: event.seq).data)
        if finish.outcome is not None:
            setattr(self, finish.outcome, getattr(self, finish.outcome) + 1)
        if finish.score is not None:
            self._keep_the_best(finish.score)

    def _keep_the_best(self, score: int) -> None:
        if self.best_score is None or score > self.best_score:
            self.best_score = score
