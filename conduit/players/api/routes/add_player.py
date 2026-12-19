from django.http import HttpRequest
from ninja import Status

from conduit.core.api import RouteResponses
from conduit.players.api.routes.router import router
from conduit.players.api.schemas import PlayerSchemaInbound, PlayerSchemaOutbound
from conduit.players.models import Player
from conduit.players.services import PlayerRoster


@router.post(
    "/players",
    summary="Add a player",
    response=RouteResponses.of(201, PlayerSchemaOutbound, errors=[401, 403, 422]),
)
def add_player(request: HttpRequest, payload: PlayerSchemaInbound) -> Status[Player]:
    roster = PlayerRoster(request.auth.group_id)
    added = roster.add(payload.nickname, payload.avatar, payload.timeZone)
    return Status(201, added)
