from django.http import HttpRequest
from ninja import Path

from conduit.core.api import RouteResponses
from conduit.items.api.routes.router import router
from conduit.items.api.schemas import ItemListSchemaOutbound
from conduit.items.services import HeldItem, PlayerItems
from conduit.players.services import GroupPlayers


@router.get(
    "/players/{player_id}/items",
    summary="List what a player has won or been given, oldest first",
    response=RouteResponses.of(200, ItemListSchemaOutbound, errors=[401, 404, 422]),
)
def list_items(
    request: HttpRequest,
    player_id: str = Path(..., description="Any player in the group"),
) -> dict[str, list[HeldItem]]:
    player = GroupPlayers(request.auth.group_id).find(player_id)
    return {"items": PlayerItems(player).held()}
