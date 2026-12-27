import pytest

from conduit.adjustments.models import Setting
from conduit.adjustments.services import GroupSettings
from conduit.core.errors import ApiError
from conduit.core.slugs import GameSlug
from conduit.groups.models import Group
from conduit.users.models import User


@pytest.mark.django_db
class TestGroupSettings:
    def test_nothing_is_in_force_until_something_is_changed(self, group: Group) -> None:
        assert GroupSettings(group.id).in_force() == {}

    def test_a_change_is_in_force_and_comes_back(
        self, group: Group, admin_user: User
    ) -> None:
        settings = GroupSettings(group.id)

        answer = settings.change({"points.win": 10, "speed": "fast"}, by=admin_user)

        assert answer == {"points.win": 10, "speed": "fast"}
        assert settings.in_force() == answer

    def test_a_change_names_only_what_it_changes(
        self, group: Group, admin_user: User
    ) -> None:
        settings = GroupSettings(group.id)
        settings.change({"points.win": 10, "points.first-try": 3}, by=admin_user)

        settings.change({"points.win": 20}, by=admin_user)

        assert settings.in_force() == {"points.win": 20, "points.first-try": 3}

    def test_null_puts_a_setting_back_so_it_is_no_longer_listed(
        self, group: Group, admin_user: User
    ) -> None:
        settings = GroupSettings(group.id)
        settings.change({"points.win": 10, "points.first-try": 3}, by=admin_user)

        answer = settings.change({"points.win": None}, by=admin_user)

        assert answer == {"points.first-try": 3}

    def test_every_change_is_kept_with_who_made_it(
        self, group: Group, admin_user: User
    ) -> None:
        other = User.objects.create_superuser("second-admin", password="a-long-phrase")
        settings = GroupSettings(group.id)

        settings.change({"points.win": 10}, by=admin_user)
        settings.change({"points.win": 20}, by=other)
        settings.change({"points.win": None}, by=admin_user)

        history = Setting.objects.order_by("created_at")
        assert [(each.value, each.changed_by) for each in history] == [
            (10, admin_user),
            (20, other),
            (None, admin_user),
        ]

    def test_a_change_to_what_is_already_in_force_adds_nothing(
        self, group: Group, admin_user: User
    ) -> None:
        settings = GroupSettings(group.id)
        settings.change({"points.win": 10}, by=admin_user)

        settings.change({"points.win": 10, "never.set": None}, by=admin_user)

        assert Setting.objects.count() == 1

    def test_a_number_and_the_same_digits_as_text_are_different_values(
        self, group: Group, admin_user: User
    ) -> None:
        settings = GroupSettings(group.id)
        settings.change({"questions": 10}, by=admin_user)

        answer = settings.change({"questions": "10"}, by=admin_user)

        assert answer == {"questions": "10"}

    def test_a_games_settings_are_its_own(self, group: Group, admin_user: User) -> None:
        arcade = GroupSettings(group.id)
        catch = GroupSettings(group.id, "catch-the-answer")
        keepy = GroupSettings(group.id, "keepy-uppy")

        arcade.change({"speed": "slow"}, by=admin_user)
        catch.change({"speed": "fast"}, by=admin_user)

        assert arcade.in_force() == {"speed": "slow"}
        assert catch.in_force() == {"speed": "fast"}
        assert keepy.in_force() == {}

    def test_another_groups_settings_are_never_read(
        self, group: Group, admin_user: User
    ) -> None:
        GroupSettings(Group.objects.create().id).change({"speed": "fast"}, admin_user)

        assert GroupSettings(group.id).in_force() == {}

    def test_more_than_a_hundred_at_once_is_413_and_changes_nothing(
        self, group: Group, admin_user: User
    ) -> None:
        too_many = {f"key-{n}": n for n in range(GroupSettings.MOST_AT_ONCE + 1)}

        with pytest.raises(ApiError) as refusal:
            GroupSettings(group.id).change(too_many, by=admin_user)

        assert refusal.value.status == 413
        assert refusal.value.message == GroupSettings.TOO_MANY
        assert not Setting.objects.exists()

    def test_a_hundred_at_once_is_taken(self, group: Group, admin_user: User) -> None:
        a_hundred = {f"key-{n}": n for n in range(GroupSettings.MOST_AT_ONCE)}

        answer = GroupSettings(group.id).change(a_hundred, by=admin_user)

        assert answer == a_hundred

    def test_a_game_that_isnt_a_games_name_is_422(self, group: Group) -> None:
        with pytest.raises(ApiError) as refusal:
            GroupSettings(group.id, "Tic Tac Toe")

        assert refusal.value.status == 422
        assert refusal.value.message == GameSlug.NOT_A_SLUG
