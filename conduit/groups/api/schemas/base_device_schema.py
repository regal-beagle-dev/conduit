from ninja import Schema


class BaseDeviceSchema(Schema):
    name: str | None
