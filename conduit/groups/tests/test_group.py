import pytest
from django.db import IntegrityError, transaction

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.groups.models import Group


class TestGroup:
    def test_has_a_grp_id_before_it_is_saved(self) -> None:
        first, second = Group(), Group()

        assert PrefixedId.is_valid(first.id, IdPrefix.GROUP)
        assert first.id == first.pk
        assert first.id != second.id

    @pytest.mark.django_db
    def test_the_database_refuses_an_id_of_another_kind(self) -> None:
        player_id = PrefixedId.generate(IdPrefix.PLAYER)

        with (
            pytest.raises(IntegrityError, match="groups_group_id_is_grp"),
            transaction.atomic(),
        ):
            Group.objects.create(id=player_id)
