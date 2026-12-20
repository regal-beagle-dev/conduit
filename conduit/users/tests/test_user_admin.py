from django.contrib.auth import authenticate
from django.test import Client

from conduit.users.models import User


class TestUserAdmin:
    LIST = "/admin/users/user/"
    ADD = "/admin/users/user/add/"
    PASSWORD = "another-long-made-up-phrase"

    @staticmethod
    def change(user: User) -> str:
        return f"/admin/users/user/{user.id}/change/"

    def test_calls_them_adults(self, signed_in: Client, adult: User) -> None:
        page = signed_in.get(self.LIST).content.decode()

        assert "<h1>Adults</h1>" in page
        assert adult.username in page

    def test_an_adult_adds_another_who_can_then_sign_in_and_do_everything(
        self, signed_in: Client, client: Client
    ) -> None:
        response = signed_in.post(
            self.ADD,
            {
                "username": "second-adult",
                "usable_password": "true",
                "password1": self.PASSWORD,
                "password2": self.PASSWORD,
            },
        )

        assert response.status_code == 302
        added = User.objects.get(username="second-adult")
        assert added.is_staff
        assert added.is_superuser
        assert authenticate(username="second-adult", password=self.PASSWORD) == added

    def test_a_password_that_is_easy_to_guess_is_refused(
        self, signed_in: Client
    ) -> None:
        response = signed_in.post(
            self.ADD,
            {
                "username": "second-adult",
                "usable_password": "true",
                "password1": "password",
                "password2": "password",
            },
        )

        assert response.status_code == 200
        assert not User.objects.filter(username="second-adult").exists()

    def test_an_adults_page_asks_for_no_permissions_or_permission_groups(
        self, signed_in: Client, adult: User
    ) -> None:
        page = signed_in.get(self.change(adult)).content.decode()

        assert 'name="username"' in page
        assert 'name="is_active"' in page
        for left_out in ("groups", "user_permissions", "is_superuser", "is_staff"):
            assert f'name="{left_out}"' not in page

    def test_an_adult_can_be_switched_off_and_stays_an_adult(
        self, signed_in: Client, adult: User
    ) -> None:
        other = User.objects.create_superuser("second-adult", password=self.PASSWORD)

        response = signed_in.post(self.change(other), {"username": "second-adult"})

        assert response.status_code == 302
        other.refresh_from_db()
        assert not other.is_active
        assert other.is_staff
        assert other.is_superuser

    def test_an_adult_cant_be_deleted(self, signed_in: Client, adult: User) -> None:
        response = signed_in.post(
            f"/admin/users/user/{adult.id}/delete/", {"post": "yes"}
        )

        assert response.status_code == 403
        assert User.objects.filter(pk=adult.pk).exists()

    def test_never_shows_a_password(self, signed_in: Client, adult: User) -> None:
        page = signed_in.get(self.change(adult)).content.decode()

        assert adult.password not in page
