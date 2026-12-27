import pytest

from conduit.users.models import User
from conduit.users.services import PinShape, UserPin


@pytest.mark.django_db
class TestUserPin:
    @staticmethod
    def user_with_pin(username: str, pin: str) -> User:
        user = User.objects.create_user(username, password="a-long-made-up-phrase")
        UserPin(user).set(pin)
        user.save()
        return user

    def test_a_user_has_no_pin_until_one_is_set(self, admin_user: User) -> None:
        assert not UserPin(admin_user).is_set()
        assert not UserPin(admin_user).matches("")

    def test_a_pin_that_was_set_matches_and_another_doesnt(
        self, admin_user: User
    ) -> None:
        pin = UserPin(admin_user)

        pin.set("4071")

        assert pin.is_set()
        assert pin.matches("4071")
        assert not pin.matches("4072")

    def test_the_pin_itself_is_never_kept(self, admin_user: User) -> None:
        UserPin(admin_user).set("4071")

        assert "4071" not in admin_user.pin_hash

    def test_setting_changes_nothing_in_the_database_until_the_user_is_saved(
        self, admin_user: User
    ) -> None:
        UserPin(admin_user).set("4071")

        assert User.objects.get(pk=admin_user.pk).pin_hash == ""

    def test_a_pin_that_isnt_shaped_like_one_is_refused(self, admin_user: User) -> None:
        with pytest.raises(ValueError, match=PinShape.NOT_A_PIN):
            UserPin(admin_user).set("four")

        assert not UserPin(admin_user).is_set()

    def test_knows_when_someone_else_has_a_pin(self, admin_user: User) -> None:
        self.user_with_pin("second-user", "4071")

        assert UserPin(admin_user).is_someone_elses("4071")
        assert not UserPin(admin_user).is_someone_elses("4072")

    def test_a_users_own_pin_isnt_someone_elses(self, admin_user: User) -> None:
        UserPin(admin_user).set("4071")
        admin_user.save()

        assert not UserPin(admin_user).is_someone_elses("4071")
