from django.http import HttpRequest, HttpResponse

from conduit.core.api import RouteResponses
from conduit.core.api.routes.router import router
from conduit.core.api.schemas import ProfileSchemaInbound
from conduit.core.services import Profile
from conduit.devices.cookies import DeviceCookie
from conduit.players.api.schemas import PlayerSchemaOutbound
from conduit.players.models import Player


@router.put(
    "/profile",
    summary="Start playing as a player, in a new session",
    response=RouteResponses.of(200, PlayerSchemaOutbound, errors=[401, 403, 404, 422]),
)
def start_playing(
    request: HttpRequest, response: HttpResponse, payload: ProfileSchemaInbound
) -> Player:
    player = Profile(request.auth).start_playing(payload.id, payload.session)
    DeviceCookie.for_device(request.auth.id).set_on(response)
    return player
