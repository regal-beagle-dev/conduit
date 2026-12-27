import json

import pytest
from django.core.exceptions import RequestDataTooBig
from django.http import Http404, HttpRequest
from django.test import RequestFactory
from ninja import NinjaAPI
from ninja.errors import AuthenticationError, HttpError, ValidationError

from conduit.core.errors import (
    ApiError,
    ErrorHandlers,
    ErrorResponse,
    ValidationSentence,
)


class TestErrorHandlers:
    @pytest.fixture
    def api(self) -> NinjaAPI:
        api = NinjaAPI(
            urls_namespace="test-error-handlers", docs_url=None, openapi_url=None
        )
        ErrorHandlers(api).install()
        return api

    @pytest.fixture
    def request_(self, rf: RequestFactory) -> HttpRequest:
        return rf.get("/api/v1/anything")

    def test_an_api_error_keeps_its_status_and_sentence(
        self, api: NinjaAPI, request_: HttpRequest
    ) -> None:
        response = api.on_exception(request_, ApiError(413, "That save is too big"))

        assert response.status_code == 413
        assert json.loads(response.content) == {"error": "That save is too big"}

    def test_an_api_error_without_a_sentence_gets_the_usual_one(
        self, api: NinjaAPI, request_: HttpRequest
    ) -> None:
        response = api.on_exception(request_, ApiError(404))

        assert response.status_code == 404
        assert json.loads(response.content) == {
            "error": ErrorResponse.default_message(404)
        }

    def test_an_api_error_can_say_how_many_seconds_to_wait(
        self, api: NinjaAPI, request_: HttpRequest
    ) -> None:
        locked = api.on_exception(request_, ApiError(429, retry_after=90))
        open_ = api.on_exception(request_, ApiError(404))

        assert locked.status_code == 429
        assert locked["Retry-After"] == "90"
        assert "Retry-After" not in open_

    def test_a_request_that_doesnt_match_says_what_is_wrong(
        self, api: NinjaAPI, request_: HttpRequest
    ) -> None:
        missing_nickname = ValidationError(
            [{"type": "missing", "loc": ("body", "payload", "nickname"), "msg": ""}]
        )

        response = api.on_exception(request_, missing_nickname)

        assert response.status_code == 422
        assert json.loads(response.content) == {"error": "nickname is missing"}

    def test_a_body_ninja_cant_read_is_a_request_that_doesnt_match(
        self, api: NinjaAPI, request_: HttpRequest
    ) -> None:
        response = api.on_exception(
            request_, HttpError(400, "Cannot parse request body")
        )

        assert response.status_code == 422
        assert json.loads(response.content) == {"error": ValidationSentence.NOT_JSON}

    @pytest.mark.parametrize(
        ("error", "status"),
        [
            (AuthenticationError(), 401),
            (HttpError(403, "CSRF check Failed"), 403),
            (Http404("No Player matches the given query."), 404),
            (RequestDataTooBig("Request body exceeded the limit."), 413),
        ],
    )
    def test_an_error_ninja_or_django_raised_gets_our_sentence_not_theirs(
        self, api: NinjaAPI, request_: HttpRequest, error: Exception, status: int
    ) -> None:
        response = api.on_exception(request_, error)

        assert response.status_code == status
        assert json.loads(response.content) == {
            "error": ErrorResponse.default_message(status)
        }

    def test_a_crash_is_left_for_django_to_report(
        self, api: NinjaAPI, request_: HttpRequest
    ) -> None:
        with pytest.raises(RuntimeError):
            api.on_exception(request_, RuntimeError("a bug"))
