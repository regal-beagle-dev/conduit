from django.http import HttpRequest

from conduit.adjustments.api.routes.router import router
from conduit.adjustments.api.schemas import (
    SettingsSchemaInbound,
    SettingsSchemaOutbound,
)
from conduit.adjustments.services import GroupSettings
from conduit.core.api import RouteResponses
from conduit.users.services import PinHolders


@router.patch(
    "/settings",
    summary="Change some of the arcade's own settings, with an admin's PIN",
    response=RouteResponses.of(
        200, SettingsSchemaOutbound, errors=[401, 403, 413, 422, 429]
    ),
)
def change_settings(
    request: HttpRequest, payload: SettingsSchemaInbound
) -> dict[str, dict[str, int | str]]:
    admin = PinHolders().holder_of(payload.pin)
    settings = GroupSettings(request.auth.group_id)
    return {"settings": settings.change(payload.settings, by=admin)}
