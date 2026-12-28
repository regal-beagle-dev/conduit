from django.contrib.admin.utils import quote
from django.test import Client

from conduit.adjustments.admin import SettingAdmin
from conduit.adjustments.models import Setting
from conduit.adjustments.services import GroupSettings
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.users.models import User


class TestSettingAdmin:
    LIST = "/admin/adjustments/setting/"

    @staticmethod
    def page_of(setting: Setting) -> str:
        return f"/admin/adjustments/setting/{quote(setting.id)}/change/"

    def test_lists_every_change_with_who_made_it_and_where(
        self, signed_in: Client, group: Group, admin_user: User
    ) -> None:
        GroupSettings(group.id).change({"points.win": 10}, by=admin_user)
        GroupSettings(group.id, "catch-the-answer").change(
            {"speed.divide": "fast"}, by=admin_user
        )
        GroupSettings(group.id).change({"points.win": None}, by=admin_user)

        page = signed_in.get(self.LIST).content.decode()

        assert "<h1>Changed settings</h1>" in page
        for shown in (
            "points.win",
            "speed.divide",
            "catch-the-answer",
            "first-admin",
            SettingAdmin.THE_ARCADE,
            SettingAdmin.PUT_BACK,
        ):
            assert shown in page

    def test_says_who_each_change_is_for(
        self, signed_in: Client, group: Group, player: Player, admin_user: User
    ) -> None:
        GroupSettings(group.id).change({"points.win": 10}, by=admin_user)
        GroupSettings(group.id, player=player).change(
            {"math.add.up-to": "100"}, by=admin_user
        )

        page = signed_in.get(self.LIST)

        shown = {
            each.key: SettingAdmin(Setting, None).who_for(each)
            for each in page.context["cl"].result_list
        }
        assert shown == {"points.win": SettingAdmin.EVERYONE, "math.add.up-to": "Comet"}

    def test_a_changes_page_shows_it(
        self, signed_in: Client, group: Group, admin_user: User
    ) -> None:
        GroupSettings(group.id).change({"points.win": 10}, by=admin_user)
        setting = Setting.objects.get()

        page = signed_in.get(self.page_of(setting)).content.decode()

        assert setting.id in page
        assert 'name="value"' not in page

    def test_a_change_cant_be_added_edited_or_deleted(
        self, signed_in: Client, group: Group, admin_user: User
    ) -> None:
        GroupSettings(group.id).change({"points.win": 10}, by=admin_user)
        setting = Setting.objects.get()
        other = {"group": group.id, "key": "points.win", "value": "99"}

        added = signed_in.post("/admin/adjustments/setting/add/", other)
        edited = signed_in.post(self.page_of(setting), other)
        deleted = signed_in.post(
            f"/admin/adjustments/setting/{quote(setting.id)}/delete/", {"post": "yes"}
        )

        assert (added.status_code, edited.status_code, deleted.status_code) == (
            403,
            403,
            403,
        )
        assert Setting.objects.get().value == 10
