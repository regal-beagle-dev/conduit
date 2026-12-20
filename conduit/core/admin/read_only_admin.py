from django.db.models import Model
from django.http import HttpRequest

from conduit.core.admin.kept_forever_admin import KeptForeverAdmin


class ReadOnlyAdmin(KeptForeverAdmin):
    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(
        self, request: HttpRequest, obj: Model | None = None
    ) -> bool:
        return False
