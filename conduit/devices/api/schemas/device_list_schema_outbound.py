from ninja import Schema
from pydantic import Field

from conduit.devices.api.schemas.device_schema_outbound import DeviceSchemaOutbound


class DeviceListSchemaOutbound(Schema):
    devices: list[DeviceSchemaOutbound] = Field(
        description="Every device in the group, in the order they joined"
    )
