from datetime import datetime

from django.contrib import admin
from django.utils.safestring import SafeString

from conduit.core.admin import PrettyJson, ReadOnlyInline
from conduit.events.models import SetAsideEvent


class SetAsideEventInline(ReadOnlyInline):
    model = SetAsideEvent
    verbose_name_plural = "Set aside from this run"
    ordering = ("created_at",)
    fields = ("reason", "arrived", "sent")
    readonly_fields = fields

    @admin.display(description="Arrived")
    def arrived(self, set_aside: SetAsideEvent) -> datetime:
        return set_aside.created_at

    @admin.display(description="As it was sent")
    def sent(self, set_aside: SetAsideEvent) -> SafeString:
        return PrettyJson.of(set_aside.data)
