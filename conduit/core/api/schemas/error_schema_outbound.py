from ninja import Schema
from pydantic import Field


class ErrorSchemaOutbound(Schema):
    error: str = Field(
        description="A sentence a person can read",
        examples=["Nobody is playing on this device"],
    )
