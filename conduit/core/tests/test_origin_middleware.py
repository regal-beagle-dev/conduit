import json

import pytest
from django.http import HttpRequest, HttpResponse
from django.test import Client, RequestFactory
from pytest_django import Settings

from conduit.core.errors import ErrorResponse
from conduit.core.middleware import OriginMiddleware


class TestOriginMiddleware:
    WRITES = ("post", "put", "patch", "delete")

    @staticmethod
    def pass_through(request: HttpRequest) -> HttpResponse:
        return OriginMiddleware(lambda _: HttpResponse("let through"))(request)

    @staticmethod
    def assert_refused(response: HttpResponse) -> None:
        assert response.status_code == 403
        assert json.loads(response.content) == {
            "error": ErrorResponse.default_message(403)
        }

    @pytest.mark.parametrize("method", WRITES)
    def test_lets_a_write_from_the_arcade_through(
        self, rf: RequestFactory, settings: Settings, method: str
    ) -> None:
        request = getattr(rf, method)(
            "/api/v1/anything", headers={"origin": settings.ARCADE_ORIGIN}
        )

        assert self.pass_through(request).content == b"let through"

    @pytest.mark.parametrize("method", WRITES)
    def test_refuses_a_write_from_another_site(
        self, rf: RequestFactory, method: str
    ) -> None:
        request = getattr(rf, method)(
            "/api/v1/anything", headers={"origin": "https://evil.example"}
        )

        self.assert_refused(self.pass_through(request))

    @pytest.mark.parametrize("method", WRITES)
    def test_refuses_a_write_that_doesnt_say_where_it_came_from(
        self, rf: RequestFactory, method: str
    ) -> None:
        self.assert_refused(self.pass_through(getattr(rf, method)("/api/v1/anything")))

    @pytest.mark.parametrize(
        "almost",
        [
            "http://arcade.test",
            "https://arcade.test:8443",
            "https://arcade.test.evil.example",
            "https://sub.arcade.test",
            "null",
            "",
        ],
    )
    def test_refuses_an_origin_that_is_nearly_the_arcades(
        self, rf: RequestFactory, almost: str
    ) -> None:
        request = rf.post("/api/v1/anything", headers={"origin": almost})

        self.assert_refused(self.pass_through(request))

    @pytest.mark.parametrize("method", ["get", "head", "options"])
    def test_lets_a_read_through_wherever_it_came_from(
        self, rf: RequestFactory, method: str
    ) -> None:
        request = getattr(rf, method)(
            "/api/v1/anything", headers={"origin": "https://evil.example"}
        )

        assert self.pass_through(request).content == b"let through"

    def test_leaves_addresses_outside_the_api_alone(self, rf: RequestFactory) -> None:
        request = rf.post("/admin/login", headers={"origin": "https://evil.example"})

        assert self.pass_through(request).content == b"let through"

    def test_forgives_a_trailing_slash_in_the_setting(
        self, rf: RequestFactory, settings: Settings
    ) -> None:
        settings.ARCADE_ORIGIN = "https://arcade.test/"
        request = rf.post("/api/v1/anything", headers={"origin": "https://arcade.test"})

        assert self.pass_through(request).content == b"let through"

    def test_is_switched_on_for_the_real_api(self, client: Client) -> None:
        self.assert_refused(client.delete("/api/v1/profile"))
