from datetime import datetime
from typing import Annotated

from pydantic import BeforeValidator, Field

from conduit.core.times import InboundTime
from conduit.saves.api.schemas.base_save_schema import BaseSaveSchema


class SaveSchemaInbound(BaseSaveSchema):
    session: str = Field(
        description="The session the game was saved in. It has to be this player's",
        examples=["ses_gia2h14tN0X6W5tQHHZjDGyu"],
    )
    savedAt: Annotated[datetime, BeforeValidator(InboundTime.validate)] = Field(
        description=(
            "When the game saved, by the device's clock. Any ISO 8601 time. One in "
            "the future is kept as the moment it arrived"
        ),
        examples=["2026-12-17T18:40:00Z"],
    )
