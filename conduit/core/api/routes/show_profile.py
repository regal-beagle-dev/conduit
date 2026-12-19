from django.http import HttpRequest

from conduit.core.api import RouteResponses
from conduit.core.api.routes.router import router
from conduit.core.services import Profile
from conduit.players.api.schemas import PlayerSchemaOutbound
from conduit.players.models import Player


@router.get(
    "/profile",
    summary="Say who is playing on this device",
    response=RouteResponses.of(200, PlayerSchemaOutbound, errors=[401]),
)
def show_profile(request: HttpRequest) -> Player:
    return Profile(request.auth).player()
