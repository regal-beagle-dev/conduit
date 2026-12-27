from conduit.core.errors import ApiError
from conduit.users.models import User
from conduit.users.services.pin_lock import PinLock
from conduit.users.services.user_pin import UserPin


class PinHolders:
    NOT_AN_ADMINS = "That isn't an admin's PIN"
    LOCKED = "Too many wrong PINs. Wait a few minutes and try again"

    def __init__(self) -> None:
        self.lock = PinLock()

    def holder_of(self, pin: str) -> User:
        wait = self.lock.seconds_left()
        if wait:
            raise ApiError(429, self.LOCKED, retry_after=wait)
        for admin in self._admins_with_a_pin():
            if UserPin(admin).matches(pin):
                return admin
        self.lock.note_a_wrong_pin()
        raise ApiError(403, self.NOT_AN_ADMINS)

    @staticmethod
    def _admins_with_a_pin() -> list[User]:
        admins = User.objects.filter(is_active=True, **User.ADMIN)
        return list(admins.exclude(pin_hash="").order_by("date_joined", "id"))
