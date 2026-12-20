from django.contrib import admin
from django.test import RequestFactory

from conduit.core.admin import ReadOnlyInline
from conduit.core.models import Session
from conduit.runs.models import Run
from conduit.users.models import User


class TestReadOnlyInline:
    def test_lets_an_admin_look_and_nothing_else(
        self, admin_user: User, session: Session
    ) -> None:
        class RunsOfASession(ReadOnlyInline):
            model = Run

        request = RequestFactory().get("/admin/")
        request.user = admin_user
        inline = RunsOfASession(Session, admin.site)

        assert inline.has_view_permission(request, session)
        assert not inline.has_add_permission(request, session)
        assert not inline.has_change_permission(request, session)
        assert not inline.has_delete_permission(request, session)

    def test_offers_no_empty_rows_and_no_delete_boxes(self) -> None:
        assert (ReadOnlyInline.extra, ReadOnlyInline.can_delete) == (0, False)
