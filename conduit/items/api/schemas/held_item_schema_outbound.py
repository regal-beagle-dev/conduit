from datetime import datetime
from typing import Annotated

from ninja import Schema
from pydantic import Field, PlainSerializer

from conduit.core.slugs import GameSlug, ItemSlug
from conduit.core.times import ContractTime


class HeldItemSchemaOutbound(Schema):
    item: str = Field(
        description="The item's id: its slot, a dot, and its name",
        examples=[ItemSlug.EXAMPLE],
        pattern=ItemSlug.PATTERN,
    )
    at: Annotated[datetime, PlainSerializer(ContractTime.format, return_type=str)] = (
        Field(
            description="When the player first got it, in UTC",
            examples=[ContractTime.EXAMPLE],
        )
    )
    how: str = Field(
        description="How they got it: won in a game, given by a grown-up, or bought",
        examples=["won"],
    )
    game: str | None = Field(
        description="The game whose run awarded it, or null if it wasn't won",
        examples=["tic-tac-toe"],
        pattern=GameSlug.PATTERN,
    )
    note: str | None = Field(
        description="What the grown-up wrote with a gift, or null if it wasn't given",
        examples=[None],
    )
    cost: int | None = Field(
        description="What was paid for it in points, or null if it wasn't bought",
        examples=[None],
    )
