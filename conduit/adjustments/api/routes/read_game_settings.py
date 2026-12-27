from django.http import HttpRequest
from ninja import Path

from conduit.adjustments.api.routes.router import router
from conduit.adjustments.api.schemas import SettingsSchemaOutbound
from conduit.adjustments.services import GroupSettings
from conduit.core.api import RouteResponses


@router.get(
    "/games/{game}/settings",
    summary="Read one game's settings that an admin has changed",
    response=RouteResponses.of(200, SettingsSchemaOutbound, errors=[401, 422]),
)
def read_game_settings(
    request: HttpRequest,
    game: str = Path(..., description="The game's folder name, such as tic-tac-toe"),
) -> dict[str, dict[str, int | str]]:
    return {"settings": GroupSettings(request.auth.group_id, game).in_force()}
