from conduit.core.ids import IdPrefix
from conduit.core.services import GroupScope
from conduit.devices.models import Device


class GroupDevices(GroupScope):
    def __init__(self, group_id: str) -> None:
        super().__init__(Device.objects.filter(group_id=group_id), IdPrefix.DEVICE)
