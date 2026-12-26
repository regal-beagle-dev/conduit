from datetime import datetime

from django.contrib import admin
from django.db.models import Model
from django.forms import ModelForm
from django.http import HttpRequest

from conduit.core.admin import KeptForeverAdmin
from conduit.items.forms import GiftAdminForm
from conduit.items.models import Gift


@admin.register(Gift)
class GiftAdmin(KeptForeverAdmin):
    form = GiftAdminForm
    list_display = ("player", "item", "note", "given_by", "given")
    list_filter = (("player", admin.RelatedOnlyFieldListFilter),)
    list_select_related = ("player", "given_by")
    search_fields = ("item", "note", "player__nickname")
    ordering = ("-created_at",)
    readonly_fields = ("given_by", "given", "id")

    class Media:
        js = ("js/gift-items.js",)

    def get_fields(
        self, request: HttpRequest, obj: Gift | None = None
    ) -> tuple[str, ...]:
        chosen_by_an_admin = ("player", "item", "note")
        if obj is None:
            return chosen_by_an_admin
        return (*chosen_by_an_admin, *self.readonly_fields)

    # A gift can't be taken back, so once it is given it can only be read.
    def has_change_permission(
        self, request: HttpRequest, obj: Model | None = None
    ) -> bool:
        return False

    def save_model(
        self, request: HttpRequest, obj: Gift, form: ModelForm, change: bool
    ) -> None:
        obj.given_by = request.user
        super().save_model(request, obj, form, change)

    @admin.display(description="Given", ordering="created_at")
    def given(self, gift: Gift) -> datetime:
        return gift.created_at
