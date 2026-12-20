from datetime import datetime

from django.contrib import admin
from django.db.models import Max, QuerySet
from django.http import HttpRequest

from conduit.core.admin import KeptForeverAdmin
from conduit.players.forms import PlayerAdminForm
from conduit.players.models import Player


@admin.register(Player)
class PlayerAdmin(KeptForeverAdmin):
    form = PlayerAdminForm
    list_display = ("nickname", "time_zone", "last_played", "added")
    search_fields = ("nickname",)
    ordering = ("created_at",)
    readonly_fields = ("id", "added")

    def get_fields(
        self, request: HttpRequest, obj: Player | None = None
    ) -> tuple[str, ...]:
        chosen_by_an_admin = ("nickname", "time_zone")
        if obj is None:
            return chosen_by_an_admin
        return (*chosen_by_an_admin, *self.readonly_fields)

    def get_queryset(self, request: HttpRequest) -> QuerySet:
        players = super().get_queryset(request)
        return players.annotate(last_played_at=Max("sessions__runs__started_at"))

    @admin.display(description="Added", ordering="created_at")
    def added(self, player: Player) -> datetime:
        return player.created_at

    @admin.display(description="Last played", ordering="last_played_at")
    def last_played(self, player: Player) -> datetime | None:
        return player.last_played_at
