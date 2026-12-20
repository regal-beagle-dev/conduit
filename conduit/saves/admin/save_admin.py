from django.contrib import admin
from django.db.models import OuterRef, QuerySet, Subquery
from django.http import HttpRequest
from django.utils.html import format_html
from django.utils.safestring import SafeString

from conduit.core.admin import PrettyJson, ReadOnlyAdmin
from conduit.saves.models import Save


@admin.register(Save)
class SaveAdmin(ReadOnlyAdmin):
    list_display = ("player", "game", "saved_at", "is_current")
    list_filter = ("game", ("player", admin.RelatedOnlyFieldListFilter))
    list_select_related = ("player",)
    search_fields = ("game", "player__nickname")
    ordering = ("player__nickname", "game", *Save.NEWEST_FIRST)
    fields = ("player", "game", "saved_at", "is_current", "kept", "id", "session")

    def get_queryset(self, request: HttpRequest) -> QuerySet:
        of_the_same_game = Save.objects.filter(
            player=OuterRef("player"), game=OuterRef("game")
        ).order_by(*Save.NEWEST_FIRST)
        return (
            super()
            .get_queryset(request)
            .annotate(current_id=Subquery(of_the_same_game.values("id")[:1]))
        )

    @admin.display(description="Current")
    def is_current(self, save: Save) -> SafeString | None:
        if save.id != save.current_id:
            return None
        return format_html(
            '<span class="arcade-pill arcade-pill--complete">{}</span>', "Current"
        )

    @admin.display(description="What the game saved")
    def kept(self, save: Save) -> SafeString:
        return PrettyJson.of(save.data)
