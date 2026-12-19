from django.db.models import QuerySet
from django.http import HttpRequest

from conduit.core.api import RouteResponses
from conduit.players.api.routes.router import router
from conduit.players.api.schemas import PlayerListSchemaOutbound
from conduit.players.models import Player
from conduit.players.services import GroupPlayers


@router.get(
    "/players",
    summary="List the group's players, in the order they were added",
    response=RouteResponses.of(200, PlayerListSchemaOutbound, errors=[401]),
)
def list_players(request: HttpRequest) -> dict[str, QuerySet[Player]]:
    return {"players": GroupPlayers(request.auth.group_id).all()}
