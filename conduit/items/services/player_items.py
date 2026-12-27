from collections.abc import Iterator

from conduit.events.models import Event
from conduit.events.services import AwardReading
from conduit.items.models import Gift, Purchase
from conduit.items.services.held_item import HeldItem
from conduit.players.models import Player


class PlayerItems:
    def __init__(self, player: Player) -> None:
        self.player = player

    def held(self) -> list[HeldItem]:
        first_of_each: dict[str, HeldItem] = {}
        every_way = [*self._won(), *self._given(), *self._bought()]
        for found in sorted(every_way, key=lambda held: held.at):
            first_of_each.setdefault(found.item, found)
        return list(first_of_each.values())

    def holding(self, item: str) -> HeldItem | None:
        return next((held for held in self.held() if held.item == item), None)

    def _won(self) -> Iterator[HeldItem]:
        awards = (
            Event.objects.filter(type=Event.AWARD, run__session__player=self.player)
            .select_related("run")
            .order_by("at", "created_at", "id")
        )
        for award in awards:
            item = AwardReading(award.data).item
            if item is not None:
                yield HeldItem(item, award.at, HeldItem.WON, game=award.run.game)

    def _given(self) -> Iterator[HeldItem]:
        for gift in Gift.objects.filter(player=self.player).order_by(
            "created_at", "id"
        ):
            yield HeldItem(gift.item, gift.created_at, HeldItem.GIVEN, note=gift.note)

    def _bought(self) -> Iterator[HeldItem]:
        bought = Purchase.objects.filter(player=self.player).order_by(
            "created_at", "id"
        )
        for purchase in bought:
            yield HeldItem(
                purchase.item, purchase.created_at, HeldItem.BOUGHT, cost=purchase.cost
            )
