from typing import Any

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.forms import ModelForm
from django.http import HttpRequest

from conduit.core.admin import KeptForeverAdmin
from conduit.users.forms import UserAdminForm
from conduit.users.models import User
from conduit.users.services import UserPin


@admin.register(User)
class UserAdmin(KeptForeverAdmin, DjangoUserAdmin):
    ADMIN_BOX = "is_superuser"
    ADMIN_BOX_SAYS = {ADMIN_BOX: "Admin"}
    ADMIN_BOX_MEANS = {
        ADMIN_BOX: "An admin can sign in to this page and do everything on it."
    }

    form = UserAdminForm
    list_display = ("username", "is_an_admin", "has_a_pin", "is_active", "last_login")
    list_filter = ()
    search_fields = ("username",)
    ordering = ("username",)
    filter_horizontal = ()
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Access", {"fields": (ADMIN_BOX, "is_active")}),
        ("PIN", {"fields": ("has_a_pin", "new_pin")}),
        ("Seen", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "usable_password",
                    "password1",
                    "password2",
                    ADMIN_BOX,
                ),
            },
        ),
    )
    readonly_fields = ("last_login", "date_joined", "has_a_pin")

    def get_form(
        self, request: HttpRequest, obj: User | None = None, **kwargs: Any
    ) -> type[ModelForm]:
        kwargs.setdefault("labels", self.ADMIN_BOX_SAYS)
        kwargs.setdefault("help_texts", self.ADMIN_BOX_MEANS)
        return super().get_form(request, obj, **kwargs)

    def get_changeform_initial_data(self, request: HttpRequest) -> dict[str, Any]:
        return {self.ADMIN_BOX: True, **super().get_changeform_initial_data(request)}

    def save_model(
        self, request: HttpRequest, obj: User, form: ModelForm, change: bool
    ) -> None:
        obj.is_admin = obj.is_superuser
        super().save_model(request, obj, form, change)

    @admin.display(description="Admin", boolean=True, ordering=ADMIN_BOX)
    def is_an_admin(self, user: User) -> bool:
        return user.is_admin

    @admin.display(description="Has a PIN", boolean=True)
    def has_a_pin(self, user: User) -> bool:
        return UserPin(user).is_set()
