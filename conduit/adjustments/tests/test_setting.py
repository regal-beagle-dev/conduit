import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from conduit.adjustments.models import Setting
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.users.models import User


@pytest.mark.django_db
class TestSetting:
    @staticmethod
    def changed(group: Group, by: User, **more: object) -> Setting:
        about = {"key": "points.win", "value": 10, **more}
        return Setting.objects.create(group=group, changed_by=by, **about)

    def test_gets_a_set_id_and_is_the_arcades_own_unless_a_game_is_named(
        self, group: Group, admin_user: User
    ) -> None:
        setting = self.changed(group, admin_user)

        assert PrefixedId.is_valid(setting.id, IdPrefix.SETTING)
        assert setting.game == Setting.THE_ARCADES_OWN

    def test_is_for_everyone_unless_a_player_is_named(
        self, group: Group, player: Player, admin_user: User
    ) -> None:
        everyones = self.changed(group, admin_user)
        theirs = self.changed(group, admin_user, player=player)

        assert everyones.player is None
        assert theirs.player == player

    def test_the_player_it_is_for_cant_be_deleted_from_under_it(
        self, group: Group, player: Player, admin_user: User
    ) -> None:
        self.changed(group, admin_user, player=player)

        with pytest.raises(ProtectedError):
            player.delete()

    def test_is_called_a_changed_setting(self) -> None:
        assert Setting._meta.verbose_name_plural == "changed settings"

    def test_keeps_a_number_or_text_as_it_was_sent(
        self, group: Group, admin_user: User
    ) -> None:
        number = self.changed(group, admin_user)
        text = self.changed(
            group, admin_user, game="catch-the-answer", key="speed", value="fast"
        )

        number.refresh_from_db()
        text.refresh_from_db()

        assert number.value == 10
        assert text.value == "fast"

    def test_a_setting_put_back_has_no_value(
        self, group: Group, admin_user: User
    ) -> None:
        put_back = self.changed(group, admin_user, value=None)

        put_back.refresh_from_db()

        assert put_back.value is None

    @pytest.mark.parametrize(
        ("field", "wrong", "constraint"),
        [
            ("key", "Points Win", "adjustments_setting_key_is_a_key"),
            ("game", "Tic Tac Toe", "adjustments_setting_game_is_a_game_or_blank"),
        ],
    )
    def test_the_database_refuses_a_key_or_a_game_that_isnt_one(
        self, group: Group, admin_user: User, field: str, wrong: str, constraint: str
    ) -> None:
        with pytest.raises(IntegrityError, match=constraint), transaction.atomic():
            self.changed(group, admin_user, **{field: wrong})

    def test_the_database_refuses_an_id_of_another_kind(
        self, group: Group, admin_user: User
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="adjustments_setting_id_is_set"),
            transaction.atomic(),
        ):
            self.changed(group, admin_user, id=PrefixedId.generate(IdPrefix.GIFT))

    def test_the_admin_who_changed_it_cant_be_deleted_from_under_it(
        self, group: Group, admin_user: User
    ) -> None:
        self.changed(group, admin_user)

        with pytest.raises(ProtectedError):
            admin_user.delete()
