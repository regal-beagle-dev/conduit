import pytest

from conduit.core.slugs import ItemSlug


class TestItemSlug:
    @pytest.mark.parametrize(
        "item", ["head.wizard-hat", "hand.oak-staff", "top.tee", "eyes.3d-glasses"]
    )
    def test_is_a_slot_a_dot_and_a_name(self, item: str) -> None:
        assert ItemSlug.is_valid(item)

    def test_is_at_most_40_characters(self) -> None:
        assert ItemSlug.is_valid("head." + "h" * 35)
        assert not ItemSlug.is_valid("head." + "h" * 36)

    @pytest.mark.parametrize(
        "item",
        [
            "",
            "wizard-hat",
            "head.",
            ".wizard-hat",
            "Head.wizard-hat",
            "head.Wizard-Hat",
            "head2.wizard-hat",
            "head.wizard hat",
            "head.wizard.hat",
            "head.wizard-hat\n",
            None,
            7,
        ],
    )
    def test_is_nothing_else(self, item: object) -> None:
        assert not ItemSlug.is_valid(item)

    def test_says_which_slot_an_item_goes_in(self) -> None:
        assert ItemSlug.slot_of("hand.oak-staff") == "hand"

    @pytest.mark.parametrize("item", ["oak-staff", None, {"item": "hand.oak-staff"}])
    def test_gives_no_slot_for_what_isnt_an_item(self, item: object) -> None:
        assert ItemSlug.slot_of(item) is None
