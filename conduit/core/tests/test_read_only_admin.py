from django.contrib import admin
from django.contrib.admin.utils import quote
from django.test import Client, RequestFactory

from conduit.core.admin import KeptForeverAdmin, ReadOnlyAdmin
from conduit.runs.models import Run
from conduit.users.models import User


class TestReadOnlyAdmin:
    def test_lets_an_admin_look_and_nothing_else(
        self, admin_user: User, run: Run
    ) -> None:
        request = RequestFactory().get("/admin/")
        request.user = admin_user
        page = ReadOnlyAdmin(Run, admin.site)

        assert page.has_view_permission(request, run)
        assert not page.has_add_permission(request)
        assert not page.has_change_permission(request, run)
        assert not page.has_delete_permission(request, run)

    def test_keeps_everything_too(self) -> None:
        assert issubclass(ReadOnlyAdmin, KeptForeverAdmin)

    def test_a_page_built_on_it_can_be_read(self, signed_in: Client, run: Run) -> None:
        assert signed_in.get("/admin/runs/run/").status_code == 200
        assert (
            signed_in.get(f"/admin/runs/run/{quote(run.id)}/change/").status_code == 200
        )

    def test_a_page_built_on_it_refuses_to_add_or_change(
        self, signed_in: Client, run: Run
    ) -> None:
        change = f"/admin/runs/run/{quote(run.id)}/change/"

        assert signed_in.get("/admin/runs/run/add/").status_code == 403
        assert signed_in.post(change, {"game": "another-game"}).status_code == 403
        run.refresh_from_db()
        assert run.game == "tic-tac-toe"

    def test_a_page_built_on_it_has_no_save_button(
        self, signed_in: Client, run: Run
    ) -> None:
        page = signed_in.get(
            f"/admin/runs/run/{quote(run.id)}/change/"
        ).content.decode()

        assert 'name="_save"' not in page
