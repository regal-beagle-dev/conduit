from collections.abc import Iterable
from datetime import datetime, timedelta

from django.utils import timezone

from conduit.events.models import Event
from conduit.events.services.run_state import RunState
from conduit.runs.models import Run


class RunStatus:
    SILENCE_THAT_MEANS_ABANDONED = timedelta(minutes=30)

    def __init__(self, run: Run, events: Iterable[Event] | None = None) -> None:
        self.run = run
        self.events = events

    @property
    def finish(self) -> Event | None:
        return self._first_finish(self._loaded())

    def state(self, now: datetime | None = None) -> RunState:
        events = self._loaded()
        seqs = {event.seq for event in events}
        finish = self._first_finish(events)
        if finish is not None:
            return self._finished_state(finish.seq, seqs)
        if len(seqs) < max(seqs, default=0):
            return RunState.INCOMPLETE
        last_heard = max((event.at for event in events), default=self.run.started_at)
        silence = (now or timezone.now()) - last_heard
        if silence >= self.SILENCE_THAT_MEANS_ABANDONED:
            return RunState.ABANDONED
        return RunState.PLAYING

    def _loaded(self) -> list[Event]:
        return list(self.run.events.all() if self.events is None else self.events)

    @staticmethod
    def _first_finish(events: list[Event]) -> Event | None:
        finishes = [event for event in events if event.type == Event.FINISH]
        return min(finishes, key=lambda event: event.seq, default=None)

    @staticmethod
    def _finished_state(finish_seq: int, seqs: set[int]) -> RunState:
        up_to_the_finish = sum(1 for seq in seqs if seq <= finish_seq)
        if up_to_the_finish == finish_seq:
            return RunState.COMPLETE
        return RunState.INCOMPLETE
