from ninja import Schema
from pydantic import Field

from conduit.events.api.schemas.set_aside_event_schema_outbound import (
    SetAsideEventSchemaOutbound,
)


class EventReceiptSchemaOutbound(Schema):
    accepted: int = Field(
        description="How many events are filed under the run, repeats included",
        examples=[99],
    )
    setAside: list[SetAsideEventSchemaOutbound] = Field(
        alias="set_aside",
        description="Events that were kept but couldn't be filed. Don't resend them",
    )
