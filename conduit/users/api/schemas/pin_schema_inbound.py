from ninja import Schema
from pydantic import Field, field_validator

from conduit.users.services import PinShape


class PinSchemaInbound(Schema):
    pin: str = Field(
        description="An admin's PIN: 4 to 8 digits, as text",
        examples=[PinShape.EXAMPLE],
        json_schema_extra={"pattern": "^[0-9]{4,8}$"},
    )

    @field_validator("pin", mode="before")
    @classmethod
    def four_to_eight_digits(cls, value: object) -> str:
        return PinShape.checked(value)
