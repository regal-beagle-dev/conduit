from collections import defaultdict

from django.db.models import QuerySet

from conduit.events.models import Event
from conduit.events.services.run_status import RunStatus


class PlayedRuns:
    def __init__(self, runs: QuerySet) -> None:
        self.runs = runs

    def statuses(self) -> list[RunStatus]:
        events_of: defaultdict[str, list[Event]] = defaultdict(list)
        for event in Event.objects.filter(run__in=self.runs).order_by("seq"):
            events_of[event.run_id].append(event)
        return [RunStatus(run, events_of[run.id]) for run in self.runs]
