from typing import ClassVar

from ninja import Schema
from pydantic import Field, field_validator

from conduit.items.models import Purchase


class PurchaseSchemaInbound(Schema):
    NOT_A_COST: ClassVar[str] = (
        f"cost must be a whole number from {Purchase.LEAST_COST} "
        f"to {Purchase.MOST_COST}"
    )

    cost: int = Field(
        description="What the item costs in points, as the lobby's list has it",
        examples=[100],
        json_schema_extra={
            "minimum": Purchase.LEAST_COST,
            "maximum": Purchase.MOST_COST,
        },
    )

    @field_validator("cost", mode="before")
    @classmethod
    def a_whole_number_in_range(cls, value: object) -> int:
        is_whole = isinstance(value, int) and not isinstance(value, bool)
        if not is_whole or not Purchase.LEAST_COST <= value <= Purchase.MOST_COST:
            raise ValueError(cls.NOT_A_COST)
        return value
