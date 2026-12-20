from django.contrib import admin
from django.db.models import Model
from django.http import HttpRequest


class KeptForeverAdmin(admin.ModelAdmin):
    def has_delete_permission(
        self, request: HttpRequest, obj: Model | None = None
    ) -> bool:
        return False
