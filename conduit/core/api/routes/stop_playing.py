from django.http import HttpRequest
from ninja import Status

from conduit.core.api.routes.router import router
from conduit.core.services import Profile


@router.delete("/profile", response={204: None})
def stop_playing(request: HttpRequest) -> Status[None]:
    Profile(request.auth).stop_playing()
    return Status(204, None)
