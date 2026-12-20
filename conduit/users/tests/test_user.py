import pytest
from django.db import IntegrityError, transaction

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.users.models import User


@pytest.mark.django_db
class TestUser:
    def test_gets_a_usr_id(self) -> None:
        user = User.objects.create_user("ada", password="correct horse battery")

        assert PrefixedId.is_valid(user.id, IdPrefix.USER)

    def test_is_called_a_user(self) -> None:
        assert User._meta.verbose_name == "user"
        assert User._meta.verbose_name_plural == "users"

    def test_is_only_a_user_until_made_an_admin(self) -> None:
        assert not User(username="someone").is_admin

    @pytest.mark.parametrize(
        ("is_staff", "is_superuser", "is_admin"),
        [(True, True, True), (True, False, False), (False, True, False)],
    )
    def test_is_an_admin_only_with_both_of_djangos_flags(
        self, is_staff: bool, is_superuser: bool, is_admin: bool
    ) -> None:
        user = User(username="someone", is_staff=is_staff, is_superuser=is_superuser)

        assert user.is_admin is is_admin

    def test_making_one_an_admin_sets_both_flags_and_unmaking_clears_them(self) -> None:
        user = User(username="someone")

        user.is_admin = True
        made = (user.is_staff, user.is_superuser)
        user.is_admin = False

        assert made == (True, True)
        assert (user.is_staff, user.is_superuser) == (False, False)

    def test_names_what_makes_an_admin_for_anything_that_looks_them_up(self) -> None:
        assert User(username="someone", **User.ADMIN).is_admin

    def test_the_database_refuses_an_id_of_another_kind(self) -> None:
        player_id = PrefixedId.generate(IdPrefix.PLAYER)

        with (
            pytest.raises(IntegrityError, match="users_user_id_is_usr"),
            transaction.atomic(),
        ):
            User.objects.create(id=player_id, username="ada")
