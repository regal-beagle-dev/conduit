from django.contrib.auth.hashers import check_password, make_password

from conduit.users.models import User
from conduit.users.services.pin_shape import PinShape


class UserPin:
    def __init__(self, user: User) -> None:
        self.user = user

    def is_set(self) -> bool:
        return bool(self.user.pin_hash)

    def matches(self, pin: str) -> bool:
        return self.is_set() and check_password(pin, self.user.pin_hash)

    def is_someone_elses(self, pin: str) -> bool:
        others = User.objects.exclude(pk=self.user.pk).exclude(pin_hash="")
        return any(UserPin(other).matches(pin) for other in others)

    def set(self, pin: str) -> None:
        self.user.pin_hash = make_password(PinShape.checked(pin))
