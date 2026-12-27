import pytest
from django.contrib import admin
from django.contrib.admin import AdminSite
from django.contrib.auth.models import Group as PermissionGroup
from django.http import HttpRequest
from django.test import Client, RequestFactory

from conduit.core.admin import ArcadeAdminSite
from conduit.players.models import Player
from conduit.users.models import User


class TestArcadeAdminSite:
    @staticmethod
    def asked_by(admin_user: User) -> HttpRequest:
        request = RequestFactory().get("/admin/")
        request.user = admin_user
        return request

    @staticmethod
    def names_in(sections: list[dict]) -> dict[str, list[str]]:
        return {
            section["name"]: [page["name"] for page in section["models"]]
            for section in sections
        }

    def test_is_the_site_the_admin_page_uses(self) -> None:
        assert isinstance(admin.site, ArcadeAdminSite)

    def test_calls_itself_the_arcade(self, signed_in: Client) -> None:
        page = signed_in.get("/admin/").content.decode()

        assert "<title>Run the arcade | The Arcade</title>" in page
        assert '<a href="/admin/">The Arcade</a>' in page
        assert "Django" not in page

    def test_sorts_its_pages_into_two_sections_in_a_set_order(
        self, admin_user: User
    ) -> None:
        sections = admin.site.get_app_list(self.asked_by(admin_user))

        assert self.names_in(sections) == {
            "The group": [
                "Players",
                "Gifts",
                "Devices",
                "Users",
                "Changed settings",
            ],
            "What was played": ["Runs", "Saves", "Purchases", "Set-aside events"],
        }

    def test_links_each_page_to_its_list(self, admin_user: User) -> None:
        sections = admin.site.get_app_list(self.asked_by(admin_user))

        players = sections[0]["models"][0]

        assert players["admin_url"] == "/admin/players/player/"

    def test_leaves_out_djangos_permission_groups(self, signed_in: Client) -> None:
        assert PermissionGroup not in admin.site._registry
        assert signed_in.get("/admin/auth/group/").status_code == 404

    def test_refuses_to_register_what_it_leaves_out(self) -> None:
        site = ArcadeAdminSite(name="another")

        site.register(PermissionGroup)
        site.register([PermissionGroup, Player])

        assert list(site._registry) == [Player]

    def test_shows_a_page_nobody_placed_under_everything_else(
        self, admin_user: User, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        as_django_lists_them = [
            {
                "app_label": "core",
                "models": [{"object_name": "Session", "name": "Sessions"}],
            },
            {
                "app_label": "players",
                "models": [{"object_name": "Player", "name": "Players"}],
            },
        ]
        monkeypatch.setattr(
            AdminSite, "get_app_list", lambda *asked: as_django_lists_them
        )

        sections = ArcadeAdminSite().get_app_list(self.asked_by(admin_user))

        assert self.names_in(sections) == {
            "The group": ["Players"],
            "Everything else": ["Sessions"],
        }

    def test_an_apps_own_page_still_lists_that_app(self, admin_user: User) -> None:
        sections = admin.site.get_app_list(self.asked_by(admin_user), "players")

        assert [section["app_label"] for section in sections] == ["players"]

    def test_has_no_sidebar(self, signed_in: Client) -> None:
        page = signed_in.get("/admin/users/user/").content.decode()

        assert "nav-sidebar" not in page
