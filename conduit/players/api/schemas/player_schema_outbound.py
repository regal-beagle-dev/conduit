from pydantic import Field

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.points import PlayerPointsSource
from conduit.core.times import TimeZoneName
from conduit.players.api.schemas.base_player_schema import BasePlayerSchema
from conduit.players.models import Player


class PlayerSchemaOutbound(BasePlayerSchema):
    id: str = Field(
        description="The player's id, made by the API",
        examples=["plr_2EPRDw3pe1X3GnxBfUpHgo30"],
        pattern=PrefixedId.database_pattern(IdPrefix.PLAYER),
    )
    timeZone: str = Field(
        alias="time_zone",
        description="The time zone the player's days are counted in, by its name",
        examples=[TimeZoneName.EXAMPLE],
    )
    points: int = Field(
        description="The points they have left: what they earned, less what they spent",
        examples=[140],
    )

    @staticmethod
    def resolve_points(player: Player) -> int:
        return PlayerPointsSource.left_for(player)
