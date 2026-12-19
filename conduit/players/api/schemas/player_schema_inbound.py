from typing import Any

from pydantic import Field, field_validator

from conduit.core.times import TimeZoneName
from conduit.players.api.schemas.base_player_schema import BasePlayerSchema
from conduit.players.models import Player


class PlayerSchemaInbound(BasePlayerSchema):
    nickname: str = Field(
        description="1 to 20 characters once the space around it is trimmed",
        examples=["Comet"],
        json_schema_extra={"minLength": 1, "maxLength": Player.NICKNAME_MAX_LENGTH},
    )
    avatar: dict[str, Any] = Field(
        default_factory=dict,
        description="Leave it out, or send {}. Nothing else is accepted yet",
        examples=[{}],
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
    def empty_until_the_contract_decides_its_parts(
        cls, value: object
    ) -> dict[str, Any]:
        if value != {}:
            raise ValueError("avatar must be {}")
        return {}

    @field_validator("timeZone")
    @classmethod
    def a_time_zone_the_world_has(cls, value: object) -> str:
        if not TimeZoneName.is_valid(value):
            raise ValueError(
                f"timeZone must be a time zone's name, such as {TimeZoneName.EXAMPLE}"
            )
        return value
