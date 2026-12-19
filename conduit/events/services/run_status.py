from datetime import datetime, timedelta

from django.db.models import Count, Max, Min, Q
from django.utils import timezone

from conduit.events.models import Event
from conduit.events.services.run_state import RunState
from conduit.runs.models import Run


class RunStatus:
    SILENCE_THAT_MEANS_ABANDONED = timedelta(minutes=30)

    def __init__(self, run: Run) -> None:
        self.run = run

    def state(self, now: datetime | None = None) -> RunState:
        events = self.run.events.aggregate(
            count=Count("id"),
            highest_seq=Max("seq"),
            latest_at=Max("at"),
            finish_seq=Min("seq", filter=Q(type=Event.FINISH)),
        )
        if events["finish_seq"] is not None:
            return self._finished_state(events["finish_seq"])
        if events["count"] < (events["highest_seq"] or 0):
            return RunState.INCOMPLETE
        last_heard = events["latest_at"] or self.run.started_at
        silence = (now or timezone.now()) - last_heard
        if silence >= self.SILENCE_THAT_MEANS_ABANDONED:
            return RunState.ABANDONED
        return RunState.PLAYING

    def _finished_state(self, finish_seq: int) -> RunState:
        up_to_the_finish = self.run.events.filter(seq__lte=finish_seq).count()
        if up_to_the_finish == finish_seq:
            return RunState.COMPLETE
        return RunState.INCOMPLETE
