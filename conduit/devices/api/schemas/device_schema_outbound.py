from datetime import datetime
from typing import Annotated

from pydantic import Field, PlainSerializer

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.times import ContractTime
from conduit.devices.api.schemas.base_device_schema import BaseDeviceSchema
from conduit.devices.models import Device


class DeviceSchemaOutbound(BaseDeviceSchema):
    id: str = Field(
        description="The id the device made for itself",
        examples=["dev_543a2xEDC0lLkBu47wi09qTJ"],
        pattern=PrefixedId.database_pattern(IdPrefix.DEVICE),
    )
    lastSeenAt: Annotated[
        datetime, PlainSerializer(ContractTime.format, return_type=str)
    ] = Field(
        alias="last_seen_at",
        description="When a call last arrived with this device's cookie, in UTC",
        examples=["2026-12-17T18:30:00Z"],
    )

    @staticmethod
    def resolve_name(device: Device) -> str | None:
        return device.name or None
