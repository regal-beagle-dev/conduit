from django.http import HttpRequest
from ninja import Path

from conduit.core.api import RouteResponses
from conduit.saves.api.routes.router import router
from conduit.saves.api.schemas import SaveSchemaInbound, SaveSchemaOutbound
from conduit.saves.models import Save
from conduit.saves.services import SaveKeeper


@router.put(
    "/players/{player_id}/games/{game}/saves/{save_id}",
    summary="Keep a version of a player's save, and answer with the current one",
    response=RouteResponses.of(
        200, SaveSchemaOutbound, errors=[401, 403, 404, 413, 422]
    ),
)
def write_save(
    request: HttpRequest,
    payload: SaveSchemaInbound,
    player_id: str = Path(..., description="Any player in the group"),
    game: str = Path(..., description="The game's folder name, such as tic-tac-toe"),
    save_id: str = Path(..., description="The id the device made for this version"),
) -> Save:
    keeper = SaveKeeper(request.auth.group_id)
    return keeper.keep(
        player_id, game, save_id, payload.session, payload.savedAt, payload.data
    )
