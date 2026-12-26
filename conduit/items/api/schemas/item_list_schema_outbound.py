from ninja import Schema
from pydantic import Field

from conduit.items.api.schemas.held_item_schema_outbound import HeldItemSchemaOutbound


class ItemListSchemaOutbound(Schema):
    items: list[HeldItemSchemaOutbound] = Field(
        description="Each item the player has, once, oldest first. Not the free ones"
    )
