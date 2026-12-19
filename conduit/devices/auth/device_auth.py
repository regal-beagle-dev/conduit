from django.http import HttpRequest

from conduit.core.errors import ApiError
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device


class DeviceAuth:
    NOT_JOINED = "This device hasn't joined the arcade"

    def __call__(self, request: HttpRequest) -> Device:
        device_id = DeviceCookie.from_request(request).device_id
        device = self._find(device_id) if device_id else None
        if device is None:
            raise ApiError(401, self.NOT_JOINED)
        device.mark_seen()
        return device

    @staticmethod
    def _find(device_id: str) -> Device | None:
        devices = Device.objects.select_related("current_player")
        return devices.filter(pk=device_id).first()
