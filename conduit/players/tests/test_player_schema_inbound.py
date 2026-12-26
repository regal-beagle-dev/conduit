import pytest
from pydantic import ValidationError

from conduit.players.api.schemas import PlayerSchemaInbound


class TestPlayerSchemaInbound:
    def test_takes_a_nickname_and_an_empty_avatar(self) -> None:
        player = PlayerSchemaInbound(nickname="Comet", avatar={})

        assert player.model_dump() == {
            "nickname": "Comet",
            "avatar": {},
            "timeZone": "UTC",
        }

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

    def test_takes_an_avatar_of_items_in_their_slots(self) -> None:
        avatar = {
            "head": {"item": "head.wizard-hat", "color": "#6a3fa0"},
            "hand": {"item": "hand.oak-staff"},
        }

        assert PlayerSchemaInbound(nickname="Comet", avatar=avatar).avatar == avatar

    @pytest.mark.parametrize(
        ("avatar", "sentence"),
        [
            ({"hat": "wizard"}, "avatar.hat needs an item"),
            ({"head": {"item": "hand.oak-staff"}}, "must start with its slot"),
            ({"head": {"item": "head.cap", "color": "red"}}, "six hex digits"),
        ],
    )
    def test_refuses_an_avatar_that_isnt_shaped_as_the_contract_says(
        self, avatar: dict[str, object], sentence: str
    ) -> None:
        with pytest.raises(ValidationError) as refusal:
            PlayerSchemaInbound(nickname="Comet", avatar=avatar)

        assert sentence in str(refusal.value)

    def test_needs_a_nickname(self) -> None:
        with pytest.raises(ValidationError):
            PlayerSchemaInbound(avatar={})

    def test_gives_a_player_an_empty_avatar_when_none_is_sent(self) -> None:
        assert PlayerSchemaInbound(nickname="Comet").avatar == {}

    def test_ignores_a_field_the_contract_doesnt_list(self) -> None:
        player = PlayerSchemaInbound(nickname="Comet", avatar={}, id="plr_mine")

        assert player.model_dump() == {
            "nickname": "Comet",
            "avatar": {},
            "timeZone": "UTC",
        }

    def test_takes_a_time_zone_by_its_name(self) -> None:
        player = PlayerSchemaInbound(nickname="Comet", timeZone="America/New_York")

        assert player.timeZone == "America/New_York"

    @pytest.mark.parametrize("not_a_zone", ["New York", "EST5", ""])
    def test_refuses_a_time_zone_the_world_doesnt_have(self, not_a_zone: str) -> None:
        with pytest.raises(ValidationError) as refusal:
            PlayerSchemaInbound(nickname="Comet", timeZone=not_a_zone)

        assert "timeZone must be a time zone" in str(refusal.value)

    @pytest.mark.parametrize("not_text", [None, -5, ["UTC"]])
    def test_refuses_a_time_zone_that_isnt_text(self, not_text: object) -> None:
        with pytest.raises(ValidationError):
            PlayerSchemaInbound(nickname="Comet", timeZone=not_text)
