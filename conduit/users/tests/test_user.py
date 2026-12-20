import pytest
from django.db import IntegrityError, transaction

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.users.models import User


@pytest.mark.django_db
class TestUser:
    def test_gets_a_usr_id(self) -> None:
        user = User.objects.create_user("ada", password="correct horse battery")

        assert PrefixedId.is_valid(user.id, IdPrefix.USER)

    def test_is_called_an_adult(self) -> None:
        assert User._meta.verbose_name == "adult"
        assert User._meta.verbose_name_plural == "adults"

    def test_the_database_refuses_an_id_of_another_kind(self) -> None:
        player_id = PrefixedId.generate(IdPrefix.PLAYER)

        with (
            pytest.raises(IntegrityError, match="users_user_id_is_usr"),
            transaction.atomic(),
        ):
            User.objects.create(id=player_id, username="ada")
