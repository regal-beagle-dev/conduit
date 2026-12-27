import pytest
from django.db import IntegrityError, transaction

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.users.models import WrongPin


@pytest.mark.django_db
class TestWrongPin:
    def test_gets_a_wpn_id_and_the_time_it_was_tried(self) -> None:
        wrong = WrongPin.objects.create()

        assert PrefixedId.is_valid(wrong.id, IdPrefix.WRONG_PIN)
        assert wrong.created_at is not None

    def test_keeps_nothing_of_what_was_typed(self) -> None:
        kept = {field.name for field in WrongPin._meta.get_fields()}

        assert kept == {"id", "created_at", "updated_at"}

    def test_the_database_refuses_an_id_of_another_kind(self) -> None:
        with (
            pytest.raises(IntegrityError, match="users_wrongpin_id_is_wpn"),
            transaction.atomic(),
        ):
            WrongPin.objects.create(id=PrefixedId.generate(IdPrefix.USER))
