from datetime import datetime

from pydantic_core import PydanticCustomError

from conduit.core.times.contract_time import ContractTime


class InboundTime:
    ERROR_TYPE = "contract_time"

    @classmethod
    def validate(cls, value: object) -> datetime:
        try:
            return ContractTime.parse(value)
        except ValueError as refusal:
            raise PydanticCustomError(
                cls.ERROR_TYPE, "not an ISO 8601 time"
            ) from refusal
