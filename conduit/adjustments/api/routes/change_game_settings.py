from django.http import HttpRequest
from ninja import Path

from conduit.adjustments.api.routes.router import router
from conduit.adjustments.api.schemas import (
    SettingsSchemaInbound,
    SettingsSchemaOutbound,
)
from conduit.adjustments.services import GroupSettings
from conduit.core.api import RouteResponses
from conduit.users.services import PinHolders


@router.patch(
    "/games/{game}/settings",
    summary="Change some of one game's settings, with an admin's PIN",
    response=RouteResponses.of(
        200, SettingsSchemaOutbound, errors=[401, 403, 413, 422, 429]
    ),
)
def change_game_settings(
    request: HttpRequest,
    payload: SettingsSchemaInbound,
    game: str = Path(..., description="The game's folder name, such as tic-tac-toe"),
) -> dict[str, dict[str, int | str]]:
    settings = GroupSettings(request.auth.group_id, game)
    admin = PinHolders().holder_of(payload.pin)
    return {"settings": settings.change(payload.settings, by=admin)}
