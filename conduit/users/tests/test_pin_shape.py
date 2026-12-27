import pytest

from conduit.users.services import PinShape


class TestPinShape:
    @pytest.mark.parametrize("pin", ["4071", "00000", "12345678"])
    def test_four_to_eight_digits_is_a_pin(self, pin: str) -> None:
        assert PinShape.is_valid(pin)
        assert PinShape.checked(pin) == pin

    @pytest.mark.parametrize(
        "not_a_pin",
        [
            "",
            "407",
            "123456789",
            "40 71",
            "four",
            "\uff14\uff10\uff17\uff11",
            4071,
            None,
        ],
    )
    def test_anything_else_isnt(self, not_a_pin: object) -> None:
        assert not PinShape.is_valid(not_a_pin)
        with pytest.raises(ValueError, match=PinShape.NOT_A_PIN):
            PinShape.checked(not_a_pin)
