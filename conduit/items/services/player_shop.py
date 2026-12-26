from django.db import transaction

from conduit.core.errors import ApiError
from conduit.core.slugs import ItemSlug
from conduit.items.models import Purchase
from conduit.items.services.held_item import HeldItem
from conduit.items.services.player_items import PlayerItems
from conduit.items.services.player_points import PlayerPoints
from conduit.players.models import Player


class PlayerShop:
    NOT_AN_ITEM = f"item must be an item's id, such as {ItemSlug.EXAMPLE}"
    NOT_ENOUGH = "{nickname} has {left} points, and this costs {cost}"

    def __init__(self, player: Player) -> None:
        self.player = player

    def buy(self, item: str, cost: int) -> HeldItem:
        if not ItemSlug.is_valid(item):
            raise ApiError(422, self.NOT_AN_ITEM)
        with transaction.atomic():
            # One purchase at a time for a player, so two can't spend the same points.
            Player.objects.select_for_update().get(pk=self.player.pk)
            already = PlayerItems(self.player).holding(item)
            if already is not None:
                return already
            left = PlayerPoints(self.player).left()
            if left < cost:
                raise ApiError(422, self._not_enough(left, cost))
            bought = Purchase.objects.create(player=self.player, item=item, cost=cost)
        return HeldItem(item, bought.created_at, HeldItem.BOUGHT, cost=cost)

    def _not_enough(self, left: int, cost: int) -> str:
        return self.NOT_ENOUGH.format(
            nickname=self.player.nickname, left=left, cost=cost
        )
