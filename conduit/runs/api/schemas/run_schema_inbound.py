import re
from datetime import datetime
from typing import Annotated, ClassVar

from ninja import Schema
from pydantic import BeforeValidator, Field, field_validator

from conduit.core.times import InboundTime
from conduit.runs.models import Run


class RunSchemaInbound(Schema):
    GAME_NAME: ClassVar[re.Pattern[str]] = re.compile(r"[a-z0-9-]+")
    NOT_A_GAME_NAME: ClassVar[str] = (
        "game must be a game's folder name: lowercase letters, digits and hyphens"
    )

    session: str = Field(
        description="The session the run was played in. Send the session first",
        examples=["ses_gia2h14tN0X6W5tQHHZjDGyu"],
    )
    room: None = Field(default=None, description="Always null until multiplayer exists")
    game: str = Field(
        description="The game's folder name in the arcade's deploy/games/",
        examples=["tic-tac-toe"],
        json_schema_extra={
            "pattern": "^[a-z0-9-]+$",
            "minLength": 1,
            "maxLength": Run.GAME_MAX_LENGTH,
        },
    )
    version: str = Field(
        description="The version of the game that was played. Any text",
        examples=["v1.0.1"],
        json_schema_extra={"minLength": 1},
    )
    startedAt: Annotated[datetime, BeforeValidator(InboundTime.validate)] = Field(
        description=(
            "When the run started, by the device's clock. Any ISO 8601 time. One "
            "in the future is recorded as the moment it arrived"
        ),
        examples=["2026-12-17T18:30:00Z"],
    )

    @field_validator("game")
    @classmethod
    def shaped_like_a_folder_name(cls, value: str) -> str:
        too_long = len(value) > Run.GAME_MAX_LENGTH
        if too_long or cls.GAME_NAME.fullmatch(value) is None:
            raise ValueError(cls.NOT_A_GAME_NAME)
        return value

    @field_validator("version")
    @classmethod
    def trimmed_and_not_blank(cls, value: str) -> str:
        version = value.strip()
        if not version:
            raise ValueError("version must not be blank")
        return version
