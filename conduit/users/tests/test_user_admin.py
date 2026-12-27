from django.contrib import admin
from django.contrib.admin.utils import quote
from django.contrib.auth import authenticate
from django.test import Client

from conduit.users.admin import UserAdmin
from conduit.users.forms import UserAdminForm
from conduit.users.models import User
from conduit.users.services import UserPin


class TestUserAdmin:
    LIST = "/admin/users/user/"
    ADD = "/admin/users/user/add/"
    PASSWORD = "another-long-made-up-phrase"

    @staticmethod
    def change(user: User) -> str:
        return f"/admin/users/user/{quote(user.id)}/change/"

    @staticmethod
    def as_they_are(user: User, **more: str) -> dict[str, str]:
        ticked = {
            box: "on"
            for box, is_ticked in (
                ("is_superuser", user.is_admin),
                ("is_active", user.is_active),
            )
            if is_ticked
        }
        return {"username": user.username, **ticked, **more}

    @classmethod
    def new_user(cls, **more: str) -> dict[str, str]:
        return {
            "username": "second-user",
            "usable_password": "true",
            "password1": cls.PASSWORD,
            "password2": cls.PASSWORD,
            **more,
        }

    def test_lists_users_and_says_which_are_admins(
        self, signed_in: Client, admin_user: User
    ) -> None:
        User.objects.create_user("just-a-user", password=self.PASSWORD)

        page = signed_in.get(self.LIST)

        assert "<h1>Users</h1>" in page.content.decode()
        listed = {
            user.username: user.is_admin for user in page.context["cl"].result_list
        }
        assert listed == {admin_user.username: True, "just-a-user": False}

    def test_the_admin_column_says_who_is_an_admin_not_who_is_active(self) -> None:
        page = UserAdmin(User, admin.site)
        switched_off_admin = User(username="one", is_active=False, **User.ADMIN)
        active_user = User(username="two", is_active=True)

        assert page.is_an_admin(switched_off_admin)
        assert not page.is_an_admin(active_user)

    def test_the_form_to_add_a_user_offers_admin_already_ticked(
        self, signed_in: Client
    ) -> None:
        box = signed_in.get(self.ADD).context["adminform"].form["is_superuser"]

        assert box.label == "Admin"
        assert box.value() is True

    def test_a_user_added_as_an_admin_can_sign_in_and_do_everything(
        self, signed_in: Client
    ) -> None:
        response = signed_in.post(self.ADD, self.new_user(is_superuser="on"))

        assert response.status_code == 302
        added = User.objects.get(username="second-user")
        assert added.is_admin
        assert authenticate(username="second-user", password=self.PASSWORD) == added

    def test_a_user_added_without_admin_is_only_a_user(self, signed_in: Client) -> None:
        response = signed_in.post(self.ADD, self.new_user())

        assert response.status_code == 302
        added = User.objects.get(username="second-user")
        assert not added.is_admin
        assert (added.is_staff, added.is_superuser) == (False, False)

    def test_a_password_that_is_easy_to_guess_is_refused(
        self, signed_in: Client
    ) -> None:
        weak = self.new_user(password1="password", password2="password")

        response = signed_in.post(self.ADD, weak)

        assert response.status_code == 200
        assert not User.objects.filter(username="second-user").exists()

    def test_a_users_page_has_one_box_for_admin_and_none_of_djangos_permissions(
        self, signed_in: Client, admin_user: User
    ) -> None:
        page = signed_in.get(self.change(admin_user)).content.decode()

        assert 'name="username"' in page
        assert 'name="is_active"' in page
        assert 'name="is_superuser"' in page
        assert "An admin can sign in to this page and do everything on it." in page
        for left_out in ("groups", "user_permissions", "is_staff"):
            assert f'name="{left_out}"' not in page

    def test_ticking_admin_makes_a_user_an_admin(
        self, signed_in: Client, admin_user: User
    ) -> None:
        plain = User.objects.create_user("just-a-user", password=self.PASSWORD)

        response = signed_in.post(
            self.change(plain),
            {"username": "just-a-user", "is_superuser": "on", "is_active": "on"},
        )

        assert response.status_code == 302
        plain.refresh_from_db()
        assert plain.is_admin
        assert (plain.is_staff, plain.is_superuser) == (True, True)

    def test_unticking_admin_leaves_a_user_who_cant_sign_in_here(
        self, signed_in: Client, client: Client, admin_user: User
    ) -> None:
        other = User.objects.create_superuser("second-user", password=self.PASSWORD)

        response = signed_in.post(
            self.change(other), {"username": "second-user", "is_active": "on"}
        )

        assert response.status_code == 302
        other.refresh_from_db()
        assert not other.is_admin
        assert (other.is_staff, other.is_superuser, other.is_active) == (
            False,
            False,
            True,
        )

    def test_a_user_can_be_switched_off_and_keeps_being_an_admin(
        self, signed_in: Client, admin_user: User
    ) -> None:
        other = User.objects.create_superuser("second-user", password=self.PASSWORD)

        response = signed_in.post(
            self.change(other), {"username": "second-user", "is_superuser": "on"}
        )

        assert response.status_code == 302
        other.refresh_from_db()
        assert not other.is_active
        assert other.is_admin

    def test_a_user_cant_be_deleted(self, signed_in: Client, admin_user: User) -> None:
        response = signed_in.post(
            f"/admin/users/user/{quote(admin_user.id)}/delete/", {"post": "yes"}
        )

        assert response.status_code == 403
        assert User.objects.filter(pk=admin_user.pk).exists()

    def test_never_shows_a_password(self, signed_in: Client, admin_user: User) -> None:
        page = signed_in.get(self.change(admin_user)).content.decode()

        assert admin_user.password not in page

    def test_an_admin_sets_a_pin_on_a_users_page(
        self, signed_in: Client, admin_user: User
    ) -> None:
        response = signed_in.post(
            self.change(admin_user), self.as_they_are(admin_user, new_pin="4071")
        )

        assert response.status_code == 302
        admin_user.refresh_from_db()
        assert UserPin(admin_user).matches("4071")

    def test_leaving_the_pin_empty_keeps_the_one_they_have(
        self, signed_in: Client, admin_user: User
    ) -> None:
        signed_in.post(
            self.change(admin_user), self.as_they_are(admin_user, new_pin="4071")
        )

        response = signed_in.post(
            self.change(admin_user), self.as_they_are(admin_user, new_pin="")
        )

        assert response.status_code == 302
        admin_user.refresh_from_db()
        assert UserPin(admin_user).matches("4071")

    def test_a_pin_that_isnt_4_to_8_digits_is_refused(
        self, signed_in: Client, admin_user: User
    ) -> None:
        response = signed_in.post(
            self.change(admin_user), self.as_they_are(admin_user, new_pin="four")
        )

        assert response.status_code == 200
        assert UserAdminForm.NOT_A_PIN in response.content.decode()
        admin_user.refresh_from_db()
        assert not UserPin(admin_user).is_set()

    def test_a_pin_someone_else_has_is_refused(
        self, signed_in: Client, admin_user: User
    ) -> None:
        other = User.objects.create_superuser("second-user", password=self.PASSWORD)
        signed_in.post(self.change(other), self.as_they_are(other, new_pin="4071"))

        response = signed_in.post(
            self.change(admin_user), self.as_they_are(admin_user, new_pin="4071")
        )

        assert response.status_code == 200
        assert UserAdminForm.TAKEN in response.content.decode()
        admin_user.refresh_from_db()
        assert not UserPin(admin_user).is_set()

    def test_a_users_page_says_whether_they_have_a_pin_and_never_shows_it(
        self, signed_in: Client, admin_user: User
    ) -> None:
        before = signed_in.get(self.change(admin_user)).content.decode()
        signed_in.post(
            self.change(admin_user), self.as_they_are(admin_user, new_pin="4071")
        )
        admin_user.refresh_from_db()

        after = signed_in.get(self.change(admin_user)).content.decode()

        assert "Has a PIN" in before
        assert 'name="new_pin"' in after
        assert "4071" not in after
        assert admin_user.pin_hash not in after

    def test_the_list_says_who_has_a_pin(
        self, signed_in: Client, admin_user: User
    ) -> None:
        page = UserAdmin(User, admin.site)
        without = User(username="one")
        with_one = User(username="two")
        UserPin(with_one).set("4071")

        assert not page.has_a_pin(without)
        assert page.has_a_pin(with_one)
