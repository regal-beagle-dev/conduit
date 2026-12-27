from ninja import Schema
from pydantic import Field


class SettingsSchemaOutbound(Schema):
    settings: dict[str, int | str] = Field(
        description=(
            "Every setting an admin has changed, by its key. One that was never "
            "changed, or was put back, isn't here"
        ),
        examples=[{"points.win": 10, "cost.head.wizard-hat": 80}],
    )
