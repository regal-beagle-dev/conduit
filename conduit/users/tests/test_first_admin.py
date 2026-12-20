import pytest
from django.contrib.auth import authenticate
from django.core.exceptions import ImproperlyConfigured

from conduit.users.models import User
from conduit.users.services import FirstAdmin


@pytest.mark.django_db
class TestFirstAdmin:
    PASSWORD = "a-long-made-up-phrase"

    def test_makes_the_first_admin_from_a_name_and_a_password(self) -> None:
        said = FirstAdmin("curtis", self.PASSWORD).ensure()

        made = User.objects.get()
        assert said == "Made curtis the arcade's first admin"
        assert made.username == "curtis"
        assert made.is_admin
        assert authenticate(username="curtis", password=self.PASSWORD) == made

    def test_never_keeps_the_password_itself(self) -> None:
        FirstAdmin("curtis", self.PASSWORD).ensure()

        assert self.PASSWORD not in User.objects.get().password

    def test_makes_nobody_once_the_arcade_has_an_admin(self, admin_user: User) -> None:
        said = FirstAdmin("someone-else", self.PASSWORD).ensure()

        assert said == FirstAdmin.ALREADY_THERE
        assert User.objects.get() == admin_user

    def test_never_changes_the_admin_who_is_there(self, admin_user: User) -> None:
        FirstAdmin(admin_user.username, "a-different-long-phrase").ensure()

        signed_in = authenticate(username=admin_user.username, password=self.PASSWORD)
        assert signed_in == admin_user

    def test_an_admin_who_was_switched_off_still_counts(self, admin_user: User) -> None:
        User.objects.filter(pk=admin_user.pk).update(is_active=False)

        assert FirstAdmin("curtis", self.PASSWORD).ensure() == FirstAdmin.ALREADY_THERE
        assert User.objects.count() == 1

    @pytest.mark.parametrize(
        "flags",
        [
            {"is_staff": False, "is_superuser": False},
            {"is_staff": True, "is_superuser": False},
            {"is_staff": False, "is_superuser": True},
        ],
    )
    def test_a_user_who_isnt_an_admin_doesnt_count(self, flags: dict) -> None:
        User.objects.create_user("just-a-user", password=self.PASSWORD, **flags)

        said = FirstAdmin("curtis", self.PASSWORD).ensure()

        assert said == "Made curtis the arcade's first admin"
        assert User.objects.get(username="curtis").is_admin
        assert not User.objects.get(username="just-a-user").is_admin

    def test_refuses_the_name_of_a_user_who_isnt_an_admin(self) -> None:
        plain = User.objects.create_user("curtis", password="their-own-long-phrase")

        with pytest.raises(ImproperlyConfigured) as refusal:
            FirstAdmin("curtis", self.PASSWORD).ensure()

        plain.refresh_from_db()
        assert str(refusal.value) == FirstAdmin.NAME_TAKEN
        assert not plain.is_admin
        assert plain.check_password("their-own-long-phrase")

    def test_makes_nobody_when_it_isnt_asked_to_and_says_how_to_ask(self) -> None:
        said = FirstAdmin("", "").ensure()

        assert said == FirstAdmin.NOT_ASKED_FOR
        assert "FIRST_ADMIN_USERNAME" in said
        assert "FIRST_ADMIN_PASSWORD" in said
        assert not User.objects.exists()

    @pytest.mark.parametrize(
        ("username", "password"), [("curtis", ""), ("", "a-long-made-up-phrase")]
    )
    def test_refuses_a_name_without_a_password_or_the_other_way_round(
        self, username: str, password: str
    ) -> None:
        with pytest.raises(ImproperlyConfigured) as refusal:
            FirstAdmin(username, password).ensure()

        assert str(refusal.value) == FirstAdmin.HALF_SET
        assert not User.objects.exists()

    @pytest.mark.parametrize("weak", ["abc12", "qwertyuiop", "12345678901", "curtis-c"])
    def test_refuses_a_password_that_is_easy_to_guess_and_says_why(
        self, weak: str
    ) -> None:
        with pytest.raises(ImproperlyConfigured) as refusal:
            FirstAdmin("curtis-c", weak).ensure()

        assert str(refusal.value).startswith("FIRST_ADMIN_PASSWORD can't be used: ")
        assert weak not in str(refusal.value).removeprefix("FIRST_ADMIN_PASSWORD")
        assert not User.objects.exists()

    def test_a_half_set_pair_doesnt_matter_once_there_is_an_admin(
        self, admin_user: User
    ) -> None:
        assert FirstAdmin("curtis", "").ensure() == FirstAdmin.ALREADY_THERE
