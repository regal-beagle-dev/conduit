from django.http import HttpRequest

from conduit.adjustments.api.routes.router import router
from conduit.adjustments.api.schemas import SettingsSchemaOutbound
from conduit.adjustments.services import GroupSettings
from conduit.core.api import RouteResponses


@router.get(
    "/settings",
    summary="Read the arcade's own settings that an admin has changed",
    response=RouteResponses.of(200, SettingsSchemaOutbound, errors=[401]),
)
def read_settings(request: HttpRequest) -> dict[str, dict[str, int | str]]:
    return {"settings": GroupSettings(request.auth.group_id).in_force()}
