from django.http import HttpRequest
from ninja import Status

from conduit.core.api import RouteResponses
from conduit.core.api.routes.router import router
from conduit.core.services import Profile


@router.delete(
    "/profile",
    summary="Stop playing, back to choosing a player",
    response=RouteResponses.of(204, None, errors=[401, 403]),
)
def stop_playing(request: HttpRequest) -> Status[None]:
    Profile(request.auth).stop_playing()
    return Status(204, None)
