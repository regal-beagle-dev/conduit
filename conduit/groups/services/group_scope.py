from django.db.models import QuerySet

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix
from conduit.groups.models import Device


class GroupScope:
    NO_SUCH = "No such {thing}, or it belongs to another group"

    def __init__(self, group_id: str) -> None:
        self.group_id = group_id

    def devices(self) -> QuerySet[Device]:
        in_group = Device.objects.filter(group_id=self.group_id)
        return in_group.order_by("created_at", "id")

    def device(self, device_id: str) -> Device:
        InvalidId.raise_unless_valid(device_id, IdPrefix.DEVICE)
        device = self.devices().filter(pk=device_id).first()
        if device is None:
            raise ApiError(404, self.NO_SUCH.format(thing="device"))
        return device
