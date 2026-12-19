from ninja import Schema
from pydantic import Field

from conduit.players.api.schemas.player_schema_outbound import PlayerSchemaOutbound


class PlayerListSchemaOutbound(Schema):
    players: list[PlayerSchemaOutbound] = Field(
        description="Every player in the group, in the order they were added"
    )
