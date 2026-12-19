import pytest
from django.core.exceptions import ValidationError

from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix, PrefixedId


class TestPrefixedIdField:
    def test_generates_an_id_when_the_api_makes_it(self) -> None:
        field = PrefixedIdField(prefix=IdPrefix.GROUP, auto=True)

        first, second = field.get_default(), field.get_default()

        assert PrefixedId.is_valid(first, IdPrefix.GROUP)
        assert first != second

    def test_generates_nothing_when_a_device_makes_the_id(self) -> None:
        assert not PrefixedIdField(prefix=IdPrefix.DEVICE).has_default()

    def test_is_exactly_as_long_as_an_id(self) -> None:
        assert PrefixedIdField(prefix=IdPrefix.DEVICE).max_length == 28

    def test_cannot_be_edited_when_the_api_makes_the_id(self) -> None:
        assert not PrefixedIdField(prefix=IdPrefix.GROUP, auto=True).editable
        assert PrefixedIdField(prefix=IdPrefix.DEVICE).editable

    @pytest.mark.parametrize(
        "malformed", ["", "kitchen-laptop", "dev_short", "dev_" + "a" * 25]
    )
    def test_cleaning_refuses_a_malformed_id(self, malformed: str) -> None:
        field = PrefixedIdField(prefix=IdPrefix.DEVICE)

        with pytest.raises(ValidationError):
            field.clean(malformed, None)

    def test_cleaning_refuses_an_id_of_another_kind(self) -> None:
        field = PrefixedIdField(prefix=IdPrefix.DEVICE)

        with pytest.raises(ValidationError) as refusal:
            field.clean(PrefixedId.generate(IdPrefix.PLAYER), None)

        assert refusal.value.code == "invalid_id"

    def test_cleaning_accepts_an_id_of_its_own_kind(self) -> None:
        field = PrefixedIdField(prefix=IdPrefix.DEVICE)
        device_id = PrefixedId.generate(IdPrefix.DEVICE)

        assert field.clean(device_id, None) == device_id

    def test_a_migration_records_only_the_prefix_and_who_makes_the_id(self) -> None:
        api_made = PrefixedIdField(prefix=IdPrefix.PLAYER, auto=True, primary_key=True)
        device_made = PrefixedIdField(prefix=IdPrefix.DEVICE)

        _, path, args, options = api_made.deconstruct()

        assert path == "conduit.core.fields.PrefixedIdField"
        assert args == []
        assert options == {"prefix": "plr", "auto": True, "primary_key": True}
        assert device_made.deconstruct()[3] == {"prefix": "dev"}

    def test_refuses_a_prefix_the_contract_doesnt_have(self) -> None:
        with pytest.raises(ValueError, match="xyz"):
            PrefixedIdField(prefix="xyz")
