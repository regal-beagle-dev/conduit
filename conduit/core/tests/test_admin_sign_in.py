from django.conf import settings
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.users.models import User


class TestAdminSignIn:
    LOGIN = "/admin/login/"
    PASSWORD = "a-long-made-up-phrase"

    def test_the_admin_page_sends_a_stranger_to_sign_in(self, client: Client) -> None:
        response = client.get("/admin/")

        assert response.status_code == 302
        assert response["Location"] == f"{self.LOGIN}?next=/admin/"

    def test_anyone_can_see_the_sign_in_page(self, client: Client, db: None) -> None:
        response = client.get(self.LOGIN)

        assert response.status_code == 200
        assert 'name="username"' in response.content.decode()

    def test_an_admin_signs_in_with_their_name_and_password(
        self, client: Client, admin_user: User
    ) -> None:
        response = client.post(
            self.LOGIN, {"username": admin_user.username, "password": self.PASSWORD}
        )

        assert response.status_code == 302
        assert client.get("/admin/").status_code == 200

    def test_a_wrong_password_signs_nobody_in(
        self, client: Client, admin_user: User
    ) -> None:
        response = client.post(
            self.LOGIN, {"username": admin_user.username, "password": "not-it"}
        )

        assert response.status_code == 200
        assert client.get("/admin/").status_code == 302

    def test_an_admin_who_was_switched_off_cant_sign_in(
        self, client: Client, admin_user: User
    ) -> None:
        User.objects.filter(pk=admin_user.pk).update(is_active=False)

        client.post(
            self.LOGIN, {"username": admin_user.username, "password": self.PASSWORD}
        )

        assert client.get("/admin/").status_code == 302

    def test_a_user_who_isnt_an_admin_cant_sign_in(
        self, client: Client, db: None
    ) -> None:
        User.objects.create_user("just-a-user", password=self.PASSWORD)

        response = client.post(
            self.LOGIN, {"username": "just-a-user", "password": self.PASSWORD}
        )

        assert response.status_code == 200
        assert client.get("/admin/").status_code == 302

    def test_the_cookie_that_keeps_an_admin_signed_in_goes_only_to_the_admin_page(
        self, client: Client, admin_user: User
    ) -> None:
        response = client.post(
            self.LOGIN, {"username": admin_user.username, "password": self.PASSWORD}
        )

        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        assert cookie["path"] == "/admin/"
        assert cookie["secure"]
        assert cookie["httponly"]
        assert cookie["samesite"] == "Strict"

    def test_the_cookie_that_guards_its_forms_goes_only_to_the_admin_page(
        self, client: Client, db: None
    ) -> None:
        cookie = client.get(self.LOGIN).cookies[settings.CSRF_COOKIE_NAME]

        assert cookie["path"] == "/admin/"
        assert cookie["secure"]
        assert cookie["httponly"]
        assert cookie["samesite"] == "Strict"

    def test_a_sign_in_form_from_another_site_is_refused(
        self, admin_user: User
    ) -> None:
        careful = Client(enforce_csrf_checks=True)

        response = careful.post(
            self.LOGIN, {"username": admin_user.username, "password": self.PASSWORD}
        )

        assert response.status_code == 403

    def test_a_sign_in_form_from_the_arcades_own_address_is_taken(
        self, admin_user: User
    ) -> None:
        careful = Client(enforce_csrf_checks=True)
        token = careful.get(self.LOGIN).context["csrf_token"]

        response = careful.post(
            self.LOGIN,
            {
                "username": admin_user.username,
                "password": self.PASSWORD,
                "csrfmiddlewaretoken": str(token),
            },
            headers={"origin": settings.ARCADE_ORIGIN},
        )

        assert response.status_code == 302

    def test_the_apis_writes_still_need_no_form_token(self, db: None) -> None:
        careful = Client(
            enforce_csrf_checks=True, headers={"origin": settings.ARCADE_ORIGIN}
        )
        device_id = PrefixedId.generate(IdPrefix.DEVICE)

        assert careful.put(f"/api/v1/devices/{device_id}").status_code == 204

    def test_signing_out_ends_the_session(self, signed_in: Client) -> None:
        signed_in.post("/admin/logout/")

        assert signed_in.get("/admin/").status_code == 302
