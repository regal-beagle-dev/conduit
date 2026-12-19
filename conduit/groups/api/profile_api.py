from django.http import HttpRequest
from ninja import Router

from conduit.core.errors import ApiError
from conduit.groups.api.schemas import PlayerSchemaOutbound
from conduit.groups.auth import DeviceAuth
from conduit.groups.models import Player

NOBODY_PLAYING = "Nobody is playing on this device"

router = Router(auth=DeviceAuth())


@router.get("/profile", response=PlayerSchemaOutbound)
def show_profile(request: HttpRequest) -> Player:
    player = request.auth.current_player
    if player is None:
        raise ApiError(401, NOBODY_PLAYING)
    return player
