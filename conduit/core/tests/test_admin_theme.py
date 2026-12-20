import re
from datetime import UTC, datetime
from pathlib import Path

from django.conf import settings
from django.contrib.admin.utils import quote
from django.contrib.staticfiles import finders
from django.test import Client

from conduit.users.models import User


class TestAdminTheme:
    SHEET = "css/arcade-admin.css"
    LINK = '<link rel="stylesheet" href="/static/css/arcade-admin.css">'

    @classmethod
    def sheet(cls) -> str:
        return Path(finders.find(cls.SHEET)).read_text()

    def test_every_page_loads_the_arcades_own_sheet_after_djangos(
        self, signed_in: Client
    ) -> None:
        for path in ("/admin/", "/admin/users/user/", "/admin/users/user/add/"):
            page = signed_in.get(path).content.decode()

            assert self.LINK in page
            assert page.index(self.LINK) > page.rindex("admin/css/")

    def test_the_sign_in_page_loads_it_too(self, client: Client, db: None) -> None:
        assert self.LINK in client.get("/admin/login/").content.decode()

    def test_the_sheet_is_served(self, client: Client) -> None:
        response = client.get(f"/static/{self.SHEET}")

        assert response.status_code == 200
        assert response["Content-Type"].startswith("text/css")

    def test_djangos_own_sheets_are_served(self, client: Client) -> None:
        assert client.get("/static/admin/css/base.css").status_code == 200

    def test_sets_the_same_colours_for_dark_however_dark_was_chosen(self) -> None:
        sheet = self.sheet()
        by_the_system = re.search(
            r"@media \(prefers-color-scheme: dark\) \{\s*:root \{(.*?)\}", sheet, re.S
        )
        by_the_switch = re.search(r'html\[data-theme="dark"\] \{(.*?)\}', sheet, re.S)

        assert by_the_system is not None
        assert by_the_switch is not None
        assert by_the_system[1].split() == by_the_switch[1].split()

    def test_dark_sets_every_colour_djangos_dark_sheet_sets(self) -> None:
        djangos = Path(finders.find("admin/css/dark_mode.css")).read_text()
        theirs = re.search(r'html\[data-theme="dark"\] \{(.*?)\}', djangos, re.S)[1]
        ours = re.search(r'html\[data-theme="dark"\] \{(.*?)\}', self.sheet(), re.S)[1]
        icons = {name for name in re.findall(r"(--[\w-]+):", theirs) if "icon" in name}

        missing = set(re.findall(r"(--[\w-]+):", theirs)) - icons
        missing -= set(re.findall(r"(--[\w-]+):", ours))

        assert missing == set()

    def test_shows_times_in_utc_and_says_so(
        self, signed_in: Client, admin_user: User
    ) -> None:
        signed_in_at = datetime(2026, 12, 17, 18, 30, tzinfo=UTC)
        User.objects.filter(pk=admin_user.pk).update(last_login=signed_in_at)

        page = signed_in.get("/admin/users/user/").content.decode()

        assert "17 Dec 2026, 18:30 UTC" in page

    def test_names_a_list_after_what_it_lists(self, signed_in: Client) -> None:
        page = signed_in.get("/admin/users/user/").content.decode()

        assert "<h1>Users</h1>" in page
        assert '<li aria-current="page">Users</li>' in page

    def test_leads_back_from_a_page_to_its_list(
        self, signed_in: Client, admin_user: User
    ) -> None:
        page = signed_in.get(
            f"/admin/users/user/{quote(admin_user.id)}/change/"
        ).content.decode()

        assert '<li><a href="/admin/users/user/">Users</a></li>' in page
        assert f'<li aria-current="page">{admin_user.username}</li>' in page

    def test_the_first_page_has_no_list_of_recent_actions(
        self, signed_in: Client
    ) -> None:
        assert "Recent actions" not in signed_in.get("/admin/").content.decode()

    def test_the_sheets_live_where_the_image_copies_them_from(self) -> None:
        assert Path(finders.find(self.SHEET)).is_relative_to(
            settings.BASE_DIR / "conduit"
        )
