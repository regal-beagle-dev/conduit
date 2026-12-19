from datetime import datetime
from typing import Annotated

from pydantic import Field, PlainSerializer

from conduit.core.times import ContractTime
from conduit.groups.api.schemas.base_device_schema import BaseDeviceSchema
from conduit.groups.models import Device


class DeviceSchemaOutbound(BaseDeviceSchema):
    id: str
    lastSeenAt: Annotated[datetime, PlainSerializer(ContractTime.format)] = Field(
        alias="last_seen_at"
    )

    @staticmethod
    def resolve_name(device: Device) -> str | None:
        return device.name or None
