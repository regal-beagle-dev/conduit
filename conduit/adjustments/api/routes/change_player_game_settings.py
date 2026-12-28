from django.http import HttpRequest
from ninja import Path

from conduit.adjustments.api.routes.router import router
from conduit.adjustments.api.schemas import (
    SettingsSchemaInbound,
    SettingsSchemaOutbound,
)
from conduit.adjustments.services import GroupSettings
from conduit.core.api import RouteResponses
from conduit.players.services import GroupPlayers
from conduit.users.services import PinHolders


@router.patch(
    "/players/{player_id}/games/{game}/settings",
    summary="Change some of one game's settings for one player, with a PIN",
    response=RouteResponses.of(
        200, SettingsSchemaOutbound, errors=[401, 403, 404, 413, 422, 429]
    ),
)
def change_player_game_settings(
    request: HttpRequest,
    payload: SettingsSchemaInbound,
    player_id: str = Path(..., description="Any player in the group"),
    game: str = Path(..., description="The game's folder name, such as tic-tac-toe"),
) -> dict[str, dict[str, int | str]]:
    player = GroupPlayers(request.auth.group_id).find(player_id)
    settings = GroupSettings(request.auth.group_id, game, player)
    admin = PinHolders().holder_of(payload.pin)
    return {"settings": settings.change(payload.settings, by=admin)}
