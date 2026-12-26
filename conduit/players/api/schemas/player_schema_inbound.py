from typing import Any

from pydantic import Field, field_validator

from conduit.core.times import TimeZoneName
from conduit.players.api.schemas.base_player_schema import BasePlayerSchema
from conduit.players.avatars import AvatarShape
from conduit.players.models import Player


class PlayerSchemaInbound(BasePlayerSchema):
    nickname: str = Field(
        description="1 to 20 characters once the space around it is trimmed",
        examples=["Comet"],
        json_schema_extra={"minLength": 1, "maxLength": Player.NICKNAME_MAX_LENGTH},
    )
    avatar: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "The whole avatar: every slot the player wears, each with an item "
            "that starts with the slot's name, and a color if they chose one. "
            "{} unless it is sent"
        ),
        examples=[AvatarShape.EXAMPLE],
    )
    timeZone: str = Field(
        default=TimeZoneName.DEFAULT,
        description=(
            "The time zone the player's days are counted in, by its name. UTC "
            "unless it is sent"
        ),
        examples=[TimeZoneName.EXAMPLE],
    )

    @field_validator("nickname")
    @classmethod
    def trimmed_and_not_too_long(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("nickname must be text")
        nickname = value.strip()
        if not 1 <= len(nickname) <= Player.NICKNAME_MAX_LENGTH:
            raise ValueError(
                f"nickname must be 1 to {Player.NICKNAME_MAX_LENGTH} characters"
            )
        return nickname

    @field_validator("avatar")
    @classmethod
    def an_item_in_each_slot(cls, value: object) -> dict[str, Any]:
        return AvatarShape(value).checked()

    @field_validator("timeZone")
    @classmethod
    def a_time_zone_the_world_has(cls, value: object) -> str:
        if not TimeZoneName.is_valid(value):
            raise ValueError(
                f"timeZone must be a time zone's name, such as {TimeZoneName.EXAMPLE}"
            )
        return value
