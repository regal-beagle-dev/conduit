from datetime import datetime

from django.contrib import admin

from conduit.adjustments.models import Setting
from conduit.core.admin import ReadOnlyAdmin


@admin.register(Setting)
class SettingAdmin(ReadOnlyAdmin):
    THE_ARCADE = "The arcade"
    PUT_BACK = "Put back"

    list_display = ("changed", "changed_by", "where", "key", "set_to")
    list_filter = ("game", ("changed_by", admin.RelatedOnlyFieldListFilter))
    list_select_related = ("changed_by",)
    search_fields = ("key", "game")
    ordering = ("-created_at",)
    fields = ("where", "key", "set_to", "changed_by", "changed", "id")

    @admin.display(description="Changed", ordering="created_at")
    def changed(self, setting: Setting) -> datetime:
        return setting.created_at

    @admin.display(description="Where", ordering="game")
    def where(self, setting: Setting) -> str:
        return setting.game or self.THE_ARCADE

    @admin.display(description="Set to")
    def set_to(self, setting: Setting) -> str:
        return self.PUT_BACK if setting.value is None else str(setting.value)
