from ninja import Schema
from pydantic import Field


class SetAsideEventSchemaOutbound(Schema):
    id: str | None = Field(
        alias="event_id",
        description="The id the event claimed, or null if it had none",
        examples=["evt_Xq81mBn2Lk0PzR4tYw7uVc3a"],
    )
    reason: str = Field(
        description="Why the API couldn't file the event. It was kept all the same",
        examples=["seq must be a whole number, 1 or more"],
    )
