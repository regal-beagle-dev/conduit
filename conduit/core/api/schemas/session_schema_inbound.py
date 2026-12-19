from datetime import datetime
from typing import Annotated

from ninja import Schema
from pydantic import BeforeValidator, Field

from conduit.core.times import InboundTime


class SessionSchemaInbound(Schema):
    device: str = Field(
        description="The device the session was played on",
        examples=["dev_543a2xEDC0lLkBu47wi09qTJ"],
    )
    player: str = Field(
        description="Who was playing",
        examples=["plr_2EPRDw3pe1X3GnxBfUpHgo30"],
    )
    startedAt: Annotated[datetime, BeforeValidator(InboundTime.validate)] = Field(
        description=(
            "When the player picked themselves, by the device's clock. Any ISO 8601 "
            "time. One in the future is recorded as the moment it arrived"
        ),
        examples=["2026-12-17T18:29:40Z"],
    )
