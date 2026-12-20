from django.contrib import admin
from django.test import RequestFactory

from conduit.core.admin import ReadOnlyInline
from conduit.events.admin import EventInline
from conduit.events.models import Event
from conduit.runs.models import Run
from conduit.users.models import User


class TestEventInline:
    def test_shows_a_runs_events_and_lets_nobody_touch_them(
        self, admin_user: User, run: Run
    ) -> None:
        request = RequestFactory().get("/admin/")
        request.user = admin_user
        inline = EventInline(Run, admin.site)

        assert inline.model is Event
        assert inline.has_view_permission(request, run)
        assert not inline.has_add_permission(request, run)
        assert not inline.has_change_permission(request, run)
        assert not inline.has_delete_permission(request, run)

    def test_lists_them_in_the_order_they_happened(self) -> None:
        assert EventInline.ordering == ("seq",)

    def test_is_built_to_be_read_only(self) -> None:
        assert issubclass(EventInline, ReadOnlyInline)

    def test_shows_every_column_read_only(self) -> None:
        assert EventInline.readonly_fields == EventInline.fields
        assert EventInline.fields == ("seq", "at", "type", "sent")
