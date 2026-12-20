from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils.html import format_html
from django.utils.safestring import SafeString

from conduit.core.admin import ReadOnlyAdmin
from conduit.devices.models import Device
from conduit.events.admin.event_inline import EventInline
from conduit.events.admin.set_aside_event_inline import SetAsideEventInline
from conduit.events.services import FinishReading, RunState, RunStatus
from conduit.players.models import Player
from conduit.runs.models import Run


@admin.register(Run)
class RunAdmin(ReadOnlyAdmin):
    list_display = ("game", "player", "started_at", "state", "outcome", "score")
    list_filter = ("game",)
    list_select_related = ("session__player", "session__device")
    search_fields = ("game", "session__player__nickname")
    date_hierarchy = "started_at"
    ordering = ("-started_at",)
    fields = (
        "game",
        "version",
        "player",
        "device",
        "started_at",
        "state",
        "outcome",
        "score",
        "id",
        "session",
    )
    inlines = (EventInline, SetAsideEventInline)

    def get_queryset(self, request: HttpRequest) -> QuerySet:
        return super().get_queryset(request).prefetch_related("events")

    @admin.display(description="Player", ordering="session__player__nickname")
    def player(self, run: Run) -> Player:
        return run.session.player

    @admin.display(description="Device")
    def device(self, run: Run) -> Device:
        return run.session.device

    @admin.display(description="State")
    def state(self, run: Run) -> SafeString:
        state = self._status_of(run).state().value
        return format_html(
            '<span class="arcade-pill arcade-pill--{}">{}</span>',
            state,
            state.capitalize(),
        )

    @admin.display(description="Outcome")
    def outcome(self, run: Run) -> str | None:
        finish = self._finish_that_counts(run)
        return finish.outcome if finish else None

    @admin.display(description="Score")
    def score(self, run: Run) -> int | None:
        finish = self._finish_that_counts(run)
        return finish.score if finish else None

    def _finish_that_counts(self, run: Run) -> FinishReading | None:
        status = self._status_of(run)
        if status.state() != RunState.COMPLETE:
            return None
        return FinishReading(status.finish.data)

    @staticmethod
    def _status_of(run: Run) -> RunStatus:
        return RunStatus(run, run.events.all())
