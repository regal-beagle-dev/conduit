from django.db.models import Model, QuerySet

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix
from conduit.groups.models import Device, Player


class GroupScope:
    NO_SUCH = "No such {thing}, or it belongs to another group"

    def __init__(self, group_id: str) -> None:
        self.group_id = group_id

    def devices(self) -> QuerySet[Device]:
        return self._in_order_added(Device.objects)

    def players(self) -> QuerySet[Player]:
        return self._in_order_added(Player.objects)

    def device(self, device_id: str) -> Device:
        return self._find(self.devices(), device_id, IdPrefix.DEVICE)

    def player(self, player_id: str) -> Player:
        return self._find(self.players(), player_id, IdPrefix.PLAYER)

    def _in_order_added(self, everything: QuerySet) -> QuerySet:
        return everything.filter(group_id=self.group_id).order_by("created_at", "id")

    def _find(self, in_group: QuerySet, wanted_id: str, prefix: IdPrefix) -> Model:
        InvalidId.raise_unless_valid(wanted_id, prefix)
        found = in_group.filter(pk=wanted_id).first()
        if found is None:
            raise ApiError(404, self.NO_SUCH.format(thing=prefix.name.lower()))
        return found
