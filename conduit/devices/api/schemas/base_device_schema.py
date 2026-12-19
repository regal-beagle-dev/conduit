from ninja import Schema
from pydantic import Field


class BaseDeviceSchema(Schema):
    name: str | None = Field(
        description="What people call the device, or null if nobody has named it",
        examples=["kitchen laptop"],
    )
