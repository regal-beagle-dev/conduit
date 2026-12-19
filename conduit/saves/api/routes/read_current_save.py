from django.http import HttpRequest
from ninja import Path

from conduit.core.api import RouteResponses
from conduit.saves.api.routes.router import router
from conduit.saves.api.schemas import SaveSchemaOutbound
from conduit.saves.models import Save
from conduit.saves.services import SaveKeeper


@router.get(
    "/players/{player_id}/games/{game}/saves/current",
    summary="Read a player's current save for a game: the newest one",
    response=RouteResponses.of(200, SaveSchemaOutbound, errors=[401, 404, 422]),
)
def read_current_save(
    request: HttpRequest,
    player_id: str = Path(..., description="Any player in the group"),
    game: str = Path(..., description="The game's folder name, such as tic-tac-toe"),
) -> Save:
    return SaveKeeper(request.auth.group_id).current(player_id, game)
