from django.http import HttpRequest
from ninja import PatchDict

from conduit.players.api.routes.players.router import router
from conduit.players.api.schemas import PlayerSchemaInbound, PlayerSchemaOutbound
from conduit.players.models import Player
from conduit.players.services import GroupPlayers, PlayerRoster


@router.patch("/players/{player_id}", response=PlayerSchemaOutbound)
def change_player(
    request: HttpRequest, player_id: str, payload: PatchDict[PlayerSchemaInbound]
) -> Player:
    player = GroupPlayers(request.auth.group_id).find(player_id)
    return PlayerRoster(request.auth.group_id).change(player, payload)
