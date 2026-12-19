from ninja import Schema

from conduit.groups.api.schemas.player_schema_outbound import PlayerSchemaOutbound


class PlayerListSchemaOutbound(Schema):
    players: list[PlayerSchemaOutbound]
