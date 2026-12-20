from datetime import datetime

from django.contrib import admin
from django.utils.safestring import SafeString

from conduit.core.admin import PrettyJson, ReadOnlyAdmin
from conduit.events.models import SetAsideEvent
from conduit.players.models import Player


@admin.register(SetAsideEvent)
class SetAsideEventAdmin(ReadOnlyAdmin):
    list_display = ("reason", "game", "player", "arrived")
    list_filter = ("reason",)
    list_select_related = ("run__session__player",)
    search_fields = ("reason", "run__game", "run__session__player__nickname")
    ordering = ("-created_at",)
    fields = ("reason", "run", "game", "player", "arrived", "sent")

    @admin.display(description="Game", ordering="run__game")
    def game(self, set_aside: SetAsideEvent) -> str:
        return set_aside.run.game

    @admin.display(description="Player", ordering="run__session__player__nickname")
    def player(self, set_aside: SetAsideEvent) -> Player:
        return set_aside.run.session.player

    @admin.display(description="Arrived", ordering="created_at")
    def arrived(self, set_aside: SetAsideEvent) -> datetime:
        return set_aside.created_at

    @admin.display(description="As it was sent")
    def sent(self, set_aside: SetAsideEvent) -> SafeString:
        return PrettyJson.of(set_aside.data)
