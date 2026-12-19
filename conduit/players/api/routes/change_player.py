from django.http import HttpRequest
from ninja import PatchDict, Path

from conduit.core.api import RouteResponses
from conduit.players.api.routes.router import router
from conduit.players.api.schemas import PlayerSchemaInbound, PlayerSchemaOutbound
from conduit.players.models import Player
from conduit.players.services import GroupPlayers, PlayerRoster


@router.patch(
    "/players/{player_id}",
    summary="Change a player's nickname, avatar or time zone",
    response=RouteResponses.of(200, PlayerSchemaOutbound, errors=[401, 403, 404, 422]),
)
def change_player(
    request: HttpRequest,
    payload: PatchDict[PlayerSchemaInbound],
    player_id: str = Path(..., description="Any player in the group"),
) -> Player:
    player = GroupPlayers(request.auth.group_id).find(player_id)
    return PlayerRoster(request.auth.group_id).change(player, payload)
