import pytest

from conduit.core.slugs import GameSlug


class TestGameSlug:
    @pytest.mark.parametrize("name", ["tic-tac-toe", "moria2", "a", "g" * 63])
    def test_is_a_name_of_lowercase_letters_digits_and_hyphens(self, name: str) -> None:
        assert GameSlug.is_valid(name)

    @pytest.mark.parametrize(
        "name",
        [
            "",
            "Tic-Tac-Toe",
            "tic tac toe",
            "tic_tac_toe",
            "tic-tac-toe\n",
            "games/tic-tac-toe",
            "g" * 64,
            None,
            7,
        ],
    )
    def test_is_nothing_else(self, name: object) -> None:
        assert not GameSlug.is_valid(name)
