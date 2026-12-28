from django.http import HttpRequest
from ninja import Path

from conduit.adjustments.api.routes.router import router
from conduit.adjustments.api.schemas import SettingsSchemaOutbound
from conduit.adjustments.services import GroupSettings
from conduit.core.api import RouteResponses
from conduit.players.services import GroupPlayers


@router.get(
    "/players/{player_id}/games/{game}/settings",
    summary="Read one game's settings that an admin has changed for one player",
    response=RouteResponses.of(200, SettingsSchemaOutbound, errors=[401, 404, 422]),
)
def read_player_game_settings(
    request: HttpRequest,
    player_id: str = Path(..., description="Any player in the group"),
    game: str = Path(..., description="The game's folder name, such as tic-tac-toe"),
) -> dict[str, dict[str, int | str]]:
    player = GroupPlayers(request.auth.group_id).find(player_id)
    settings = GroupSettings(request.auth.group_id, game, player)
    return {"settings": settings.in_force()}
