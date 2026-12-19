from ninja import Schema
from pydantic import Field

from conduit.leaderboards.api.schemas.leader_schema_outbound import (
    LeaderSchemaOutbound,
)


class LeaderboardSchemaOutbound(Schema):
    leaders: list[LeaderSchemaOutbound] = Field(
        description=(
            "Up to 20 of the group's players, best first, each once. A player "
            "with nothing to show isn't listed"
        )
    )
