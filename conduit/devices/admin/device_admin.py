from datetime import datetime

from django.contrib import admin
from django.http import HttpRequest

from conduit.core.admin import KeptForeverAdmin
from conduit.devices.models import Device


@admin.register(Device)
class DeviceAdmin(KeptForeverAdmin):
    NOT_NAMED = "Not named yet"

    list_display = ("called", "id", "last_seen_at", "current_player")
    list_select_related = ("current_player",)
    search_fields = ("name", "id")
    ordering = ("created_at",)
    fields = ("name", "id", "current_player", "last_seen_at", "joined")
    readonly_fields = ("id", "current_player", "last_seen_at", "joined")

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    @admin.display(description="First joined", ordering="created_at")
    def joined(self, device: Device) -> datetime:
        return device.created_at

    @admin.display(description="Device", ordering="name")
    def called(self, device: Device) -> str:
        return device.name or self.NOT_NAMED
