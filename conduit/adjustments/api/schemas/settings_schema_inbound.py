from typing import Any

from ninja import Schema
from pydantic import Field, field_validator

from conduit.adjustments.services import SettingsShape
from conduit.users.services import PinShape


class SettingsSchemaInbound(Schema):
    pin: str = Field(
        description="The PIN of the admin who is changing them: 4 to 8 digits",
        examples=[PinShape.EXAMPLE],
        json_schema_extra={"pattern": "^[0-9]{4,8}$"},
    )
    settings: dict[str, Any] = Field(
        description=(
            "Only the settings to change, each a whole number or a short text. "
            "null puts one back to what the lobby or the game shipped with"
        ),
        examples=[SettingsShape.EXAMPLE],
    )

    @field_validator("pin", mode="before")
    @classmethod
    def four_to_eight_digits(cls, value: object) -> str:
        return PinShape.checked(value)

    @field_validator("settings", mode="before")
    @classmethod
    def keys_and_values_the_contract_takes(cls, value: object) -> dict[str, Any]:
        return SettingsShape(value).checked()
