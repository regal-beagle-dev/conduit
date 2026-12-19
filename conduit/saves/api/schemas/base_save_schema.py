from typing import Any

from ninja import Schema
from pydantic import Field


class BaseSaveSchema(Schema):
    data: Any = Field(
        description="Whatever the game saved: any JSON up to 64 KB",
        examples=[{"chapter": "bridge"}],
    )
