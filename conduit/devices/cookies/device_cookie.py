from typing import Self

from django.conf import settings
from django.core.signing import BadSignature, TimestampSigner
from django.http import HttpRequest, HttpResponse

from conduit.core.ids import IdPrefix, PrefixedId


class DeviceCookie:
    SALT = "conduit.devices.device_cookie"
    PATH = "/api/"

    def __init__(self, value: str | None) -> None:
        self.value = value

    @classmethod
    def for_device(cls, device_id: str) -> Self:
        return cls(cls._signer().sign(device_id))

    @classmethod
    def from_request(cls, request: HttpRequest) -> Self:
        return cls(request.COOKIES.get(settings.DEVICE_COOKIE_NAME))

    @property
    def device_id(self) -> str | None:
        if not self.value:
            return None
        try:
            signed_value = self._signer().unsign(
                self.value, max_age=settings.DEVICE_COOKIE_MAX_AGE
            )
        except BadSignature:
            return None
        if not PrefixedId.is_valid(signed_value, IdPrefix.DEVICE):
            return None
        return signed_value

    def set_on(self, response: HttpResponse) -> None:
        response.set_cookie(
            settings.DEVICE_COOKIE_NAME,
            self.value,
            max_age=settings.DEVICE_COOKIE_MAX_AGE,
            path=self.PATH,
            secure=True,
            httponly=True,
            samesite="Strict",
        )

    @classmethod
    def _signer(cls) -> TimestampSigner:
        return TimestampSigner(salt=cls.SALT)
