from pydantic import field_validator

from conduit.groups.api.schemas.base_device_schema import BaseDeviceSchema
from conduit.groups.models import Device


class DeviceSchemaInbound(BaseDeviceSchema):
    name: str

    @field_validator("name")
    @classmethod
    def trimmed_and_not_too_long(cls, value: str) -> str:
        name = value.strip()
        if not 1 <= len(name) <= Device.NAME_MAX_LENGTH:
            raise ValueError(f"name must be 1 to {Device.NAME_MAX_LENGTH} characters")
        return name
