import pytest
from django.db.models import CheckConstraint, Q

from conduit.core.constraints import IdConstraint
from conduit.core.ids import IdPrefix, PrefixedId


class TestIdConstraint:
    def test_checks_the_id_column_against_the_prefixs_pattern(self) -> None:
        constraint = IdConstraint.for_prefix(IdPrefix.PLAYER)

        assert isinstance(constraint, CheckConstraint)
        assert constraint.condition == Q(
            id__regex=PrefixedId.database_pattern(IdPrefix.PLAYER)
        )

    def test_is_named_after_the_model_the_column_and_the_prefix(self) -> None:
        constraint = IdConstraint.for_prefix(IdPrefix.PLAYER)

        assert constraint.name == "%(app_label)s_%(class)s_id_is_plr"

    def test_can_check_a_column_other_than_id(self) -> None:
        constraint = IdConstraint.for_prefix(IdPrefix.SESSION, field="session_id")

        assert constraint.condition == Q(
            session_id__regex=PrefixedId.database_pattern(IdPrefix.SESSION)
        )
        assert constraint.name == "%(app_label)s_%(class)s_session_id_is_ses"

    def test_refuses_a_prefix_the_contract_doesnt_have(self) -> None:
        with pytest.raises(ValueError, match="xyz"):
            IdConstraint.for_prefix("xyz")
