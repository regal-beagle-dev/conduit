from django.db import transaction

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix
from conduit.devices.models import Device
from conduit.groups.models import Group


class DeviceRegistry:
    def join(self, device_id: str) -> Device:
        InvalidId.raise_unless_valid(device_id, IdPrefix.DEVICE)
        with transaction.atomic():
            home = Group.objects.home()
            device, is_new = Device.objects.get_or_create(
                id=device_id, defaults={"group": home}
            )
            if device.group_id != home.id:
                raise ApiError(404)
            if not is_new:
                device.mark_seen()
        return device
