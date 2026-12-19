from ninja import Schema


class ProfileSchemaInbound(Schema):
    id: str
    session: str
