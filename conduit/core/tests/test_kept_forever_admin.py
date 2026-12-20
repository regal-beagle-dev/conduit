from django.contrib import admin
from django.contrib.admin.utils import quote
from django.test import Client, RequestFactory

from conduit.core.admin import KeptForeverAdmin
from conduit.users.models import User


class TestKeptForeverAdmin:
    def test_lets_nobody_delete_not_even_an_admin_who_can_do_everything(
        self, admin_user: User
    ) -> None:
        request = RequestFactory().get("/admin/")
        request.user = admin_user
        page = KeptForeverAdmin(User, admin.site)

        assert admin_user.is_superuser
        assert not page.has_delete_permission(request)
        assert not page.has_delete_permission(request, admin_user)

    def test_still_lets_an_admin_add_and_change(self, admin_user: User) -> None:
        request = RequestFactory().get("/admin/")
        request.user = admin_user
        page = KeptForeverAdmin(User, admin.site)

        assert page.has_add_permission(request)
        assert page.has_change_permission(request)

    def test_a_page_built_on_it_refuses_to_delete(
        self, signed_in: Client, admin_user: User
    ) -> None:
        path = f"/admin/users/user/{quote(admin_user.id)}/delete/"

        assert signed_in.get(path).status_code == 403
        assert signed_in.post(path, {"post": "yes"}).status_code == 403
        assert User.objects.filter(pk=admin_user.pk).exists()

    def test_a_page_built_on_it_offers_no_way_to_delete_many_at_once(
        self, signed_in: Client, admin_user: User
    ) -> None:
        signed_in.post(
            "/admin/users/user/",
            {"action": "delete_selected", "_selected_action": [admin_user.id]},
        )

        assert "delete_selected" not in (
            signed_in.get("/admin/users/user/").content.decode()
        )
        assert User.objects.filter(pk=admin_user.pk).exists()
