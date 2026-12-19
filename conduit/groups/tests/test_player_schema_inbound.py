import pytest
from pydantic import ValidationError

from conduit.groups.api.schemas import PlayerSchemaInbound


class TestPlayerSchemaInbound:
    def test_takes_a_nickname_and_an_empty_avatar(self) -> None:
        player = PlayerSchemaInbound(nickname="Comet", avatar={})

        assert player.model_dump() == {"nickname": "Comet", "avatar": {}}

    def test_trims_the_space_around_a_nickname(self) -> None:
        assert PlayerSchemaInbound(nickname="  Comet\n", avatar={}).nickname == "Comet"

    @pytest.mark.parametrize("length", [1, 20])
    def test_takes_a_nickname_of_1_to_20_characters(self, length: int) -> None:
        player = PlayerSchemaInbound(nickname="c" * length, avatar={})

        assert len(player.nickname) == length

    @pytest.mark.parametrize("nickname", ["", "   ", "c" * 21])
    def test_refuses_a_nickname_that_is_blank_or_too_long(self, nickname: str) -> None:
        with pytest.raises(ValidationError) as refusal:
            PlayerSchemaInbound(nickname=nickname, avatar={})

        assert "nickname must be 1 to 20 characters" in str(refusal.value)

    def test_counts_a_letter_with_an_accent_or_an_emoji_as_one_character(self) -> None:
        nickname = "é" * 19 + "🚀"

        assert PlayerSchemaInbound(nickname=nickname, avatar={}).nickname == nickname

    @pytest.mark.parametrize("avatar", [{"hat": "wizard"}, {"parts": []}])
    def test_refuses_an_avatar_with_anything_in_it(
        self, avatar: dict[str, object]
    ) -> None:
        with pytest.raises(ValidationError) as refusal:
            PlayerSchemaInbound(nickname="Comet", avatar=avatar)

        assert "avatar must be {}" in str(refusal.value)

    @pytest.mark.parametrize("missing", ["nickname", "avatar"])
    def test_needs_both_fields(self, missing: str) -> None:
        fields = {"nickname": "Comet", "avatar": {}}
        del fields[missing]

        with pytest.raises(ValidationError):
            PlayerSchemaInbound(**fields)

    def test_ignores_a_field_the_contract_doesnt_list(self) -> None:
        player = PlayerSchemaInbound(nickname="Comet", avatar={}, id="plr_mine")

        assert player.model_dump() == {"nickname": "Comet", "avatar": {}}
