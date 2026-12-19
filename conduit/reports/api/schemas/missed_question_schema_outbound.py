from typing import Any

from ninja import Schema
from pydantic import Field


class MissedQuestionSchemaOutbound(Schema):
    question: str = Field(
        description="What was asked, as the player saw it", examples=["7 × 8"]
    )
    times: int = Field(description="How many first tries got it wrong", examples=[5])
    mostPicked: Any = Field(
        alias="most_picked",
        description="The wrong answer picked most often, or null if time ran out most",
        examples=["54"],
    )
