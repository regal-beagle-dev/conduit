from typing import Any

from ninja import Schema
from pydantic import Field


class BasePlayerSchema(Schema):
    nickname: str = Field(
        description="What the player is called. Unique in the group, whatever its case",
        examples=["Comet"],
    )
    avatar: dict[str, Any] = Field(
        description="The avatar's parts. Always {} until the contract decides them",
        examples=[{}],
    )
