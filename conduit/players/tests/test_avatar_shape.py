import pytest

from conduit.players.avatars import AvatarShape


class TestAvatarShape:
    def test_takes_an_avatar_nobody_has_dressed(self) -> None:
        assert AvatarShape({}).checked() == {}

    def test_takes_an_item_in_a_slot_with_or_without_a_color(self) -> None:
        avatar = {
            "head": {"item": "head.wizard-hat", "color": "#6a3fa0"},
            "hand": {"item": "hand.oak-staff"},
        }

        assert AvatarShape(avatar).checked() == avatar

    def test_takes_a_slot_the_contract_hasnt_named(self) -> None:
        avatar = {"tail": {"item": "tail.fox"}}

        assert AvatarShape(avatar).checked() == avatar

    @pytest.mark.parametrize("color", ["#000000", "#FFFFFF", "#6a3Fa0"])
    def test_takes_a_color_in_either_case_and_keeps_it_as_sent(
        self, color: str
    ) -> None:
        avatar = {"top": {"item": "top.tee", "color": color}}

        assert AvatarShape(avatar).checked()["top"]["color"] == color

    def test_drops_whatever_else_a_slot_carries(self) -> None:
        avatar = {"top": {"item": "top.tee", "size": "large"}}

        assert AvatarShape(avatar).checked() == {"top": {"item": "top.tee"}}

    @pytest.mark.parametrize("not_an_object", [None, [], "head.wizard-hat", 7])
    def test_refuses_what_isnt_an_object(self, not_an_object: object) -> None:
        with pytest.raises(ValueError, match="avatar must be an object"):
            AvatarShape(not_an_object).checked()

    def test_takes_20_slots_and_refuses_21(self) -> None:
        slots = "abcdefghijklmnopqrstu"
        avatar = {slot: {"item": f"{slot}.thing"} for slot in slots}

        with pytest.raises(ValueError, match="at most 20 slots"):
            AvatarShape(avatar).checked()

        del avatar["u"]
        assert len(AvatarShape(avatar).checked()) == 20

    @pytest.mark.parametrize("slot", ["Head", "head2", "left hand", ""])
    def test_refuses_a_slot_that_isnt_lowercase_letters(self, slot: str) -> None:
        with pytest.raises(ValueError, match="isn't a slot"):
            AvatarShape({slot: {"item": "head.wizard-hat"}}).checked()

    @pytest.mark.parametrize(
        "worn", [{}, {"color": "#6a3fa0"}, "head.wizard-hat", None]
    )
    def test_refuses_a_slot_with_no_item(self, worn: object) -> None:
        with pytest.raises(ValueError, match=r"avatar\.head needs an item"):
            AvatarShape({"head": worn}).checked()

    @pytest.mark.parametrize("item", ["wizard-hat", "Head.Wizard", "", None, 7])
    def test_refuses_an_item_that_isnt_shaped_like_one(self, item: object) -> None:
        with pytest.raises(
            ValueError, match=r"avatar\.head\.item must be an item's id"
        ):
            AvatarShape({"head": {"item": item}}).checked()

    def test_refuses_an_item_in_another_items_slot(self) -> None:
        with pytest.raises(ValueError, match=r"must start with its slot, as head\."):
            AvatarShape({"head": {"item": "hand.oak-staff"}}).checked()

    @pytest.mark.parametrize(
        "color", ["6a3fa0", "#6a3fa", "#6a3fa0ff", "#gggggg", "purple", "", None, 7]
    )
    def test_refuses_a_color_that_isnt_six_hex_digits(self, color: object) -> None:
        avatar = {"head": {"item": "head.wizard-hat", "color": color}}

        with pytest.raises(ValueError, match=r"avatar\.head\.color must be # and six"):
            AvatarShape(avatar).checked()
