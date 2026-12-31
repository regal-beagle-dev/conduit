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

    def test_takes_a_body_with_a_height_and_a_width(self) -> None:
        avatar = {
            "body": {"item": "body.round", "color": "#c98a5e", "tall": 90, "wide": 115}
        }

        assert AvatarShape(avatar).checked() == avatar

    @pytest.mark.parametrize("size", ["tall", "wide"])
    def test_takes_either_size_without_the_other(self, size: str) -> None:
        avatar = {"body": {"item": "body.round", size: 120}}

        assert AvatarShape(avatar).checked() == avatar

    @pytest.mark.parametrize("percent", [50, 100, 200])
    def test_takes_a_size_from_50_to_200(self, percent: int) -> None:
        avatar = {"body": {"item": "body.round", "tall": percent}}

        assert AvatarShape(avatar).checked()["body"]["tall"] == percent

    @pytest.mark.parametrize("percent", [49, 201, 0, -90, 90.5, "90", None, True, [90]])
    @pytest.mark.parametrize("size", ["tall", "wide"])
    def test_refuses_a_size_that_isnt_a_whole_number_from_50_to_200(
        self, size: str, percent: object
    ) -> None:
        avatar = {"body": {"item": "body.round", size: percent}}

        with pytest.raises(
            ValueError, match=rf"avatar\.body\.{size} must be a whole number from 50"
        ):
            AvatarShape(avatar).checked()

    @pytest.mark.parametrize("size", ["tall", "wide"])
    def test_refuses_a_size_on_anything_but_the_body(self, size: str) -> None:
        avatar = {"head": {"item": "head.wizard-hat", size: 120}}

        with pytest.raises(ValueError, match=rf"avatar\.head can't have {size}"):
            AvatarShape(avatar).checked()

    @pytest.mark.parametrize("number", [0, 7, 42, 99])
    def test_takes_a_body_with_a_number_from_0_to_99(self, number: int) -> None:
        avatar = {"body": {"item": "body.round", "tall": 90, "number": number}}

        assert AvatarShape(avatar).checked() == avatar

    @pytest.mark.parametrize("number", [-1, 100, 7.5, "7", None, True])
    def test_refuses_a_number_that_isnt_a_whole_number_from_0_to_99(
        self, number: object
    ) -> None:
        avatar = {"body": {"item": "body.round", "number": number}}

        with pytest.raises(
            ValueError, match=r"avatar\.body\.number must be a whole number from 0"
        ):
            AvatarShape(avatar).checked()

    def test_refuses_a_number_on_anything_but_the_body(self) -> None:
        avatar = {"top": {"item": "top.jersey", "number": 12}}

        with pytest.raises(ValueError, match=r"avatar\.top can't have number"):
            AvatarShape(avatar).checked()
