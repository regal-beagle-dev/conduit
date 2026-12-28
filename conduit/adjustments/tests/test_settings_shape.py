import re

import pytest

from conduit.adjustments.services import SettingsShape


class TestSettingsShape:
    def test_takes_whole_numbers_short_text_and_null(self) -> None:
        sent = {
            "points.win": 10,
            "speed.divide": "fast",
            "points.later-try": None,
            "low": SettingsShape.LEAST,
            "high": SettingsShape.MOST,
            "long": "a" * SettingsShape.TEXT_MAX_LENGTH,
        }

        assert SettingsShape(sent).checked() == sent

    def test_takes_text_long_enough_for_several_choices_joined_by_commas(self) -> None:
        tables = {"math.multiply.tables": "1,2,3,4,5,6,7,8,9,10,11,12"}

        assert SettingsShape(tables).checked() == tables
        assert SettingsShape.TEXT_MAX_LENGTH == 200

    def test_takes_nothing_to_change(self) -> None:
        assert SettingsShape({}).checked() == {}

    @pytest.mark.parametrize("sent", [None, [], "points.win", 7])
    def test_anything_but_an_object_is_refused(self, sent: object) -> None:
        with pytest.raises(ValueError, match=SettingsShape.NOT_AN_OBJECT):
            SettingsShape(sent).checked()

    @pytest.mark.parametrize("key", ["Points.Win", "points win", "", "a" * 61])
    def test_a_key_that_isnt_one_is_refused_by_name(self, key: str) -> None:
        refusal = re.escape(SettingsShape.NOT_A_KEY.format(key=key))

        with pytest.raises(ValueError, match=f"^{refusal}$"):
            SettingsShape({key: 1}).checked()

    @pytest.mark.parametrize(
        "value",
        [
            True,
            False,
            2.5,
            "",
            "a" * (SettingsShape.TEXT_MAX_LENGTH + 1),
            SettingsShape.LEAST - 1,
            SettingsShape.MOST + 1,
            ["fast"],
            {"speed": "fast"},
        ],
    )
    def test_a_value_that_isnt_one_is_refused_by_its_key(self, value: object) -> None:
        refusal = re.escape(SettingsShape.NOT_A_VALUE.format(key="points.win"))

        with pytest.raises(ValueError, match=f"^{refusal}$"):
            SettingsShape({"points.win": value}).checked()
