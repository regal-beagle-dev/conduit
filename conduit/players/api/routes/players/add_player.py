from django.http import HttpRequest
from ninja import Status

from conduit.players.api.routes.players.router import router
from conduit.players.api.schemas import PlayerSchemaInbound, PlayerSchemaOutbound
from conduit.players.models import Player
from conduit.players.services import PlayerRoster


@router.post("/players", response={201: PlayerSchemaOutbound})
def add_player(request: HttpRequest, payload: PlayerSchemaInbound) -> Status[Player]:
    roster = PlayerRoster(request.auth.group_id)
    return Status(201, roster.add(payload.nickname, payload.avatar))
