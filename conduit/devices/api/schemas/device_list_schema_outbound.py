from ninja import Schema

from conduit.devices.api.schemas.device_schema_outbound import DeviceSchemaOutbound


class DeviceListSchemaOutbound(Schema):
    devices: list[DeviceSchemaOutbound]
