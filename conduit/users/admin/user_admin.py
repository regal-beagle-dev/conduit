from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.forms import ModelForm
from django.http import HttpRequest

from conduit.core.admin import KeptForeverAdmin
from conduit.users.models import User


@admin.register(User)
class UserAdmin(KeptForeverAdmin, DjangoUserAdmin):
    list_display = ("username", "is_active", "last_login")
    list_filter = ()
    search_fields = ("username",)
    ordering = ("username",)
    filter_horizontal = ()
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Access", {"fields": ("is_active",)}),
        ("Seen", {"fields": ("last_login", "date_joined")}),
    )
    readonly_fields = ("last_login", "date_joined")

    def save_model(
        self, request: HttpRequest, obj: User, form: ModelForm, change: bool
    ) -> None:
        obj.is_staff = True
        obj.is_superuser = True
        super().save_model(request, obj, form, change)
