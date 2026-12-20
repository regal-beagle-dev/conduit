from django.contrib import admin
from django.test import RequestFactory

from conduit.core.admin import ReadOnlyInline
from conduit.events.admin import SetAsideEventInline
from conduit.events.models import SetAsideEvent
from conduit.runs.models import Run
from conduit.users.models import User


class TestSetAsideEventInline:
    def test_shows_what_was_set_aside_and_lets_nobody_touch_it(
        self, admin_user: User, run: Run
    ) -> None:
        request = RequestFactory().get("/admin/")
        request.user = admin_user
        inline = SetAsideEventInline(Run, admin.site)

        assert inline.model is SetAsideEvent
        assert inline.has_view_permission(request, run)
        assert not inline.has_add_permission(request, run)
        assert not inline.has_change_permission(request, run)
        assert not inline.has_delete_permission(request, run)

    def test_is_built_to_be_read_only(self) -> None:
        assert issubclass(SetAsideEventInline, ReadOnlyInline)

    def test_shows_every_column_read_only(self) -> None:
        assert SetAsideEventInline.readonly_fields == SetAsideEventInline.fields
        assert SetAsideEventInline.fields == ("reason", "arrived", "sent")
