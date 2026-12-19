from django.http import HttpRequest, HttpResponse
from ninja import Router, Status

from conduit.groups.api.schemas import PlayerSchemaOutbound, ProfileSchemaInbound
from conduit.groups.auth import DeviceAuth
from conduit.groups.cookies import DeviceCookie
from conduit.groups.models import Player
from conduit.groups.services import Profile

router = Router(auth=DeviceAuth())


@router.get("/profile", response=PlayerSchemaOutbound)
def show_profile(request: HttpRequest) -> Player:
    return Profile(request.auth).player()


@router.put("/profile", response=PlayerSchemaOutbound)
def start_playing(
    request: HttpRequest, response: HttpResponse, payload: ProfileSchemaInbound
) -> Player:
    player = Profile(request.auth).start_playing(payload.id, payload.session)
    DeviceCookie.for_device(request.auth.id).set_on(response)
    return player


@router.delete("/profile", response={204: None})
def stop_playing(request: HttpRequest) -> Status[None]:
    Profile(request.auth).stop_playing()
    return Status(204, None)
