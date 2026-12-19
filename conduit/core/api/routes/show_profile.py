from django.http import HttpRequest

from conduit.core.api.routes.router import router
from conduit.core.services import Profile
from conduit.players.api.schemas import PlayerSchemaOutbound
from conduit.players.models import Player


@router.get("/profile", response=PlayerSchemaOutbound)
def show_profile(request: HttpRequest) -> Player:
    return Profile(request.auth).player()
