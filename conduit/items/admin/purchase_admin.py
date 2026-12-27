from datetime import datetime

from django.contrib import admin

from conduit.core.admin import ReadOnlyAdmin
from conduit.items.models import Purchase


@admin.register(Purchase)
class PurchaseAdmin(ReadOnlyAdmin):
    list_display = ("player", "item", "cost", "bought")
    list_filter = (("player", admin.RelatedOnlyFieldListFilter),)
    list_select_related = ("player",)
    search_fields = ("item", "player__nickname")
    ordering = ("-created_at",)
    fields = ("player", "item", "cost", "bought", "id")

    @admin.display(description="Bought", ordering="created_at")
    def bought(self, purchase: Purchase) -> datetime:
        return purchase.created_at
