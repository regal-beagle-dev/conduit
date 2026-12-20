from django.contrib import admin
from django.utils.safestring import SafeString

from conduit.core.admin import PrettyJson, ReadOnlyInline
from conduit.events.models import Event


class EventInline(ReadOnlyInline):
    model = Event
    verbose_name_plural = "What happened, in order"
    ordering = ("seq",)
    fields = ("seq", "at", "type", "sent")
    readonly_fields = fields

    @admin.display(description="As it was sent")
    def sent(self, event: Event) -> SafeString:
        return PrettyJson.of(event.data)
