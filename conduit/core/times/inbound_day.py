from datetime import date

from pydantic_core import PydanticCustomError


class InboundDay:
    ERROR_TYPE = "contract_day"
    EXAMPLE = "2026-12-17"

    @classmethod
    def validate(cls, value: object) -> date:
        try:
            if not isinstance(value, str):
                raise ValueError(f"not a date like {cls.EXAMPLE}")
            return date.fromisoformat(value)
        except ValueError as refusal:
            raise PydanticCustomError(
                cls.ERROR_TYPE, "not an ISO 8601 date"
            ) from refusal
