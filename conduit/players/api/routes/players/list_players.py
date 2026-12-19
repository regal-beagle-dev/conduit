from django.db.models import QuerySet
from django.http import HttpRequest

from conduit.players.api.routes.players.router import router
from conduit.players.api.schemas import PlayerListSchemaOutbound
from conduit.players.models import Player
from conduit.players.services import GroupPlayers


@router.get("/players", response=PlayerListSchemaOutbound)
def list_players(request: HttpRequest) -> dict[str, QuerySet[Player]]:
    return {"players": GroupPlayers(request.auth.group_id).all()}
