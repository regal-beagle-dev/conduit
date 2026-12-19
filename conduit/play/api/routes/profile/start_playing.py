from django.http import HttpRequest, HttpResponse

from conduit.devices.cookies import DeviceCookie
from conduit.play.api.routes.profile.router import router
from conduit.play.api.schemas import ProfileSchemaInbound
from conduit.play.services import Profile
from conduit.players.api.schemas import PlayerSchemaOutbound
from conduit.players.models import Player


@router.put("/profile", response=PlayerSchemaOutbound)
def start_playing(
    request: HttpRequest, response: HttpResponse, payload: ProfileSchemaInbound
) -> Player:
    player = Profile(request.auth).start_playing(payload.id, payload.session)
    DeviceCookie.for_device(request.auth.id).set_on(response)
    return player
