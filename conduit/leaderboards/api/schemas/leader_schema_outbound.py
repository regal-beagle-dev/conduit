from datetime import datetime
from typing import Annotated

from ninja import Schema
from pydantic import Field, PlainSerializer

from conduit.core.times import ContractTime
from conduit.players.api.schemas import PlayerSchemaOutbound


class LeaderSchemaOutbound(Schema):
    player: PlayerSchemaOutbound = Field(
        description="The player, in the same shape as /profile"
    )
    value: int = Field(
        description="Their best score or stat, or how many times they won",
        examples=[1200],
    )
    at: Annotated[datetime, PlainSerializer(ContractTime.format, return_type=str)] = (
        Field(
            description=(
                "When the run that set the value finished, in UTC. For wins, when "
                "the latest win finished"
            ),
            examples=["2026-12-17T18:44:00Z"],
        )
    )
