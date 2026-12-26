from typing import Any

from ninja import Schema
from pydantic import Field

from conduit.players.avatars import AvatarShape


class BasePlayerSchema(Schema):
    nickname: str = Field(
        description="What the player is called. Unique in the group, whatever its case",
        examples=["Comet"],
    )
    avatar: dict[str, Any] = Field(
        description=(
            "What the player wears: an item in a slot, and a color where they "
            "chose one. {} until they have dressed"
        ),
        examples=[AvatarShape.EXAMPLE],
    )
