import pytest

from conduit.core.slugs import SettingKey


class TestSettingKey:
    @pytest.mark.parametrize(
        "key",
        ["questions", "points.win", "cost.head.wizard-hat", "speed.divide", "a" * 60],
    )
    def test_lowercase_parts_joined_by_dots_or_hyphens_is_a_key(self, key: str) -> None:
        assert SettingKey.is_valid(key)

    @pytest.mark.parametrize(
        "not_a_key",
        [
            "",
            "Points.win",
            "points win",
            "points..win",
            ".points",
            "points.",
            "points_win",
            "a" * 61,
            7,
            None,
        ],
    )
    def test_anything_else_isnt(self, not_a_key: object) -> None:
        assert not SettingKey.is_valid(not_a_key)
