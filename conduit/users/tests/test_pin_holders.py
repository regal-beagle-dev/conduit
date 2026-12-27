import pytest

from conduit.core.errors import ApiError
from conduit.users.models import User, WrongPin
from conduit.users.services import PinHolders, PinLock, UserPin


@pytest.mark.django_db
class TestPinHolders:
    @staticmethod
    def give_pin(user: User, pin: str) -> User:
        UserPin(user).set(pin)
        user.save()
        return user

    def test_finds_the_admin_whose_pin_it_is(self, admin_user: User) -> None:
        self.give_pin(admin_user, "4071")
        other = User.objects.create_superuser("second-admin", password="a-long-phrase")
        self.give_pin(other, "9920")

        assert PinHolders().holder_of("9920") == other
        assert PinHolders().holder_of("4071") == admin_user

    def test_a_pin_nobody_has_is_403_and_is_noted(self, admin_user: User) -> None:
        self.give_pin(admin_user, "4071")

        with pytest.raises(ApiError) as refusal:
            PinHolders().holder_of("4072")

        assert refusal.value.status == 403
        assert refusal.value.message == PinHolders.NOT_AN_ADMINS
        assert WrongPin.objects.count() == 1

    def test_a_right_pin_isnt_noted(self, admin_user: User) -> None:
        self.give_pin(admin_user, "4071")

        PinHolders().holder_of("4071")

        assert not WrongPin.objects.exists()

    def test_a_user_who_isnt_an_admin_has_no_pin_that_works(self) -> None:
        plain = User.objects.create_user("just-a-user", password="a-long-phrase")
        self.give_pin(plain, "4071")

        with pytest.raises(ApiError) as refusal:
            PinHolders().holder_of("4071")

        assert refusal.value.status == 403

    def test_an_admin_who_is_switched_off_has_no_pin_that_works(
        self, admin_user: User
    ) -> None:
        self.give_pin(admin_user, "4071")
        admin_user.is_active = False
        admin_user.save()

        with pytest.raises(ApiError) as refusal:
            PinHolders().holder_of("4071")

        assert refusal.value.status == 403

    def test_five_wrong_pins_lock_out_even_the_right_one(
        self, admin_user: User
    ) -> None:
        self.give_pin(admin_user, "4071")
        for _ in range(PinLock.WRONG_PINS):
            with pytest.raises(ApiError):
                PinHolders().holder_of("0000")

        with pytest.raises(ApiError) as refusal:
            PinHolders().holder_of("4071")

        assert refusal.value.status == 429
        assert refusal.value.message == PinHolders.LOCKED
        assert 590 <= refusal.value.retry_after <= 600

    def test_a_guess_while_locked_isnt_noted_so_the_lock_doesnt_grow(
        self, admin_user: User
    ) -> None:
        self.give_pin(admin_user, "4071")
        for _ in range(PinLock.WRONG_PINS + 3):
            with pytest.raises(ApiError):
                PinHolders().holder_of("0000")

        assert WrongPin.objects.count() == PinLock.WRONG_PINS
