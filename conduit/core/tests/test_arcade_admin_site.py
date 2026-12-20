from django.contrib import admin
from django.contrib.auth.models import Group as PermissionGroup
from django.test import Client

from conduit.core.admin import ArcadeAdminSite
from conduit.players.models import Player


class TestArcadeAdminSite:
    def test_is_the_site_the_admin_page_uses(self) -> None:
        assert isinstance(admin.site, ArcadeAdminSite)

    def test_calls_itself_the_arcade(self, signed_in: Client) -> None:
        page = signed_in.get("/admin/").content.decode()

        assert "<title>Run the arcade | The Arcade</title>" in page
        assert '<a href="/admin/">The Arcade</a>' in page
        assert "Django" not in page

    def test_leaves_out_djangos_permission_groups(self, signed_in: Client) -> None:
        assert PermissionGroup not in admin.site._registry
        assert signed_in.get("/admin/auth/group/").status_code == 404

    def test_refuses_to_register_what_it_leaves_out(self) -> None:
        site = ArcadeAdminSite(name="another")

        site.register(PermissionGroup)
        site.register([PermissionGroup, Player])

        assert list(site._registry) == [Player]

    def test_has_no_sidebar(self, signed_in: Client) -> None:
        page = signed_in.get("/admin/users/user/").content.decode()

        assert "nav-sidebar" not in page
