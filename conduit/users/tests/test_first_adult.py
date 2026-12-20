import pytest
from django.contrib.auth import authenticate
from django.core.exceptions import ImproperlyConfigured

from conduit.users.models import User
from conduit.users.services import FirstAdult


@pytest.mark.django_db
class TestFirstAdult:
    PASSWORD = "a-long-made-up-phrase"

    def test_makes_the_first_adult_from_a_name_and_a_password(self) -> None:
        said = FirstAdult("curtis", self.PASSWORD).ensure()

        adult = User.objects.get()
        assert said == "Made curtis the arcade's first adult"
        assert adult.username == "curtis"
        assert adult.is_staff
        assert adult.is_superuser
        assert authenticate(username="curtis", password=self.PASSWORD) == adult

    def test_never_keeps_the_password_itself(self) -> None:
        FirstAdult("curtis", self.PASSWORD).ensure()

        assert self.PASSWORD not in User.objects.get().password

    def test_makes_nobody_once_the_arcade_has_an_adult(self, adult: User) -> None:
        said = FirstAdult("someone-else", self.PASSWORD).ensure()

        assert said == FirstAdult.ALREADY_THERE
        assert User.objects.get() == adult

    def test_never_changes_the_adult_who_is_there(self, adult: User) -> None:
        FirstAdult(adult.username, "a-different-long-phrase").ensure()

        assert authenticate(username=adult.username, password=self.PASSWORD) == adult

    def test_an_adult_who_was_switched_off_still_counts(self, adult: User) -> None:
        User.objects.filter(pk=adult.pk).update(is_active=False)

        assert FirstAdult("curtis", self.PASSWORD).ensure() == FirstAdult.ALREADY_THERE
        assert User.objects.count() == 1

    def test_makes_nobody_when_it_isnt_asked_to_and_says_how_to_ask(self) -> None:
        said = FirstAdult("", "").ensure()

        assert said == FirstAdult.NOT_ASKED_FOR
        assert "FIRST_ADULT_USERNAME" in said
        assert "FIRST_ADULT_PASSWORD" in said
        assert not User.objects.exists()

    @pytest.mark.parametrize(
        ("username", "password"), [("curtis", ""), ("", "a-long-made-up-phrase")]
    )
    def test_refuses_a_name_without_a_password_or_the_other_way_round(
        self, username: str, password: str
    ) -> None:
        with pytest.raises(ImproperlyConfigured) as refusal:
            FirstAdult(username, password).ensure()

        assert str(refusal.value) == FirstAdult.HALF_SET
        assert not User.objects.exists()

    @pytest.mark.parametrize("weak", ["abc12", "qwertyuiop", "12345678901", "curtis-c"])
    def test_refuses_a_password_that_is_easy_to_guess_and_says_why(
        self, weak: str
    ) -> None:
        with pytest.raises(ImproperlyConfigured) as refusal:
            FirstAdult("curtis-c", weak).ensure()

        assert str(refusal.value).startswith("FIRST_ADULT_PASSWORD can't be used: ")
        assert weak not in str(refusal.value).removeprefix("FIRST_ADULT_PASSWORD")
        assert not User.objects.exists()

    def test_a_half_set_pair_doesnt_matter_once_there_is_an_adult(
        self, adult: User
    ) -> None:
        assert FirstAdult("curtis", "").ensure() == FirstAdult.ALREADY_THERE
