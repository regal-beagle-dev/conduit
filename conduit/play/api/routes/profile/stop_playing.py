from django.http import HttpRequest
from ninja import Status

from conduit.play.api.routes.profile.router import router
from conduit.play.services import Profile


@router.delete("/profile", response={204: None})
def stop_playing(request: HttpRequest) -> Status[None]:
    Profile(request.auth).stop_playing()
    return Status(204, None)
