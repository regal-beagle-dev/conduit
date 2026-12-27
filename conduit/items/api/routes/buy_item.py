from django.http import HttpRequest
from ninja import Path

from conduit.core.api import RouteResponses
from conduit.items.api.routes.router import router
from conduit.items.api.schemas import HeldItemSchemaOutbound, PurchaseSchemaInbound
from conduit.items.services import HeldItem, PlayerShop
from conduit.players.services import GroupPlayers


@router.put(
    "/players/{player_id}/items/{item}",
    summary="Buy an item with a player's points",
    response=RouteResponses.of(
        200, HeldItemSchemaOutbound, errors=[401, 403, 404, 422]
    ),
)
def buy_item(
    request: HttpRequest,
    payload: PurchaseSchemaInbound,
    player_id: str = Path(..., description="Any player in the group"),
    item: str = Path(..., description="The item's id: its slot, a dot and its name"),
) -> HeldItem:
    player = GroupPlayers(request.auth.group_id).find(player_id)
    return PlayerShop(player).buy(item, payload.cost)
