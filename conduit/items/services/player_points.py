from django.db.models import Sum

from conduit.events.models import Event
from conduit.events.services import PointsReading
from conduit.items.models import Purchase
from conduit.players.models import Player


class PlayerPoints:
    def __init__(self, player: Player) -> None:
        self.player = player

    def earned(self) -> int:
        paid = Event.objects.filter(
            type=Event.POINTS, run__session__player=self.player
        ).values_list("data", flat=True)
        return sum(PointsReading(data).points for data in paid.iterator())

    def spent(self) -> int:
        bought = Purchase.objects.filter(player=self.player)
        return bought.aggregate(spent=Sum("cost"))["spent"] or 0

    def left(self) -> int:
        return self.earned() - self.spent()
