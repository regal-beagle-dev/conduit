from django.conf import settings
from django.http import HttpRequest
from ninja.security import APIKeyCookie

from conduit.core.errors import ApiError
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device


class DeviceAuth(APIKeyCookie):
    NOT_JOINED = "This device hasn't joined the arcade"

    param_name = settings.DEVICE_COOKIE_NAME

    def __init__(self) -> None:
        # Ninja's own CSRF check stays off: OriginMiddleware covers every write.
        super().__init__(csrf=False)

    def authenticate(self, request: HttpRequest, key: str | None) -> Device:
        device_id = DeviceCookie(key).device_id
        device = self._find(device_id) if device_id else None
        if device is None:
            raise ApiError(401, self.NOT_JOINED)
        device.mark_seen()
        return device

    @staticmethod
    def _find(device_id: str) -> Device | None:
        devices = Device.objects.select_related("current_player")
        return devices.filter(pk=device_id).first()
