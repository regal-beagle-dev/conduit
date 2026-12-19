import pytest

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId


class TestInvalidId:
    def test_is_a_422_that_names_the_value_and_the_kind_of_id(self) -> None:
        error = InvalidId("kitchen-laptop", IdPrefix.DEVICE)

        assert isinstance(error, ApiError)
        assert error.status == 422
        assert error.message == "“kitchen-laptop” is not a device id"

    def test_is_raised_for_a_malformed_id(self) -> None:
        with pytest.raises(InvalidId):
            InvalidId.raise_unless_valid("dev_short", IdPrefix.DEVICE)

    def test_is_raised_for_an_id_of_another_kind(self) -> None:
        player_id = PrefixedId.generate(IdPrefix.PLAYER)

        with pytest.raises(InvalidId) as refusal:
            InvalidId.raise_unless_valid(player_id, IdPrefix.DEVICE)

        assert refusal.value.message == f"“{player_id}” is not a device id"

    def test_is_not_raised_for_an_id_of_the_right_kind(self) -> None:
        device_id = PrefixedId.generate(IdPrefix.DEVICE)

        InvalidId.raise_unless_valid(device_id, IdPrefix.DEVICE)
