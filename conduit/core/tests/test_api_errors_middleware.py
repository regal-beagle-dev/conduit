import json

import pytest
from django.http import (
    HttpRequest,
    HttpResponse,
    HttpResponseNotAllowed,
    HttpResponseNotFound,
    StreamingHttpResponse,
)
from django.test import Client, RequestFactory

from conduit.core.errors import ErrorResponse
from conduit.core.middleware import ApiErrorsMiddleware


class TestApiErrorsMiddleware:
    @staticmethod
    def pass_through(request: HttpRequest, response: HttpResponse) -> HttpResponse:
        return ApiErrorsMiddleware(lambda _: response)(request)

    @staticmethod
    def assert_is_the_contracts_error(response: HttpResponse, status: int) -> None:
        assert response.status_code == status
        assert response["Content-Type"] == "application/json"
        assert json.loads(response.content) == {
            "error": ErrorResponse.default_message(status)
        }
        assert int(response["Content-Length"]) == len(response.content)

    def test_reshapes_an_error_that_isnt_json(self, rf: RequestFactory) -> None:
        response = self.pass_through(
            rf.get("/api/v1/anything"), HttpResponseNotFound("<h1>Not Found</h1>")
        )

        self.assert_is_the_contracts_error(response, 404)

    def test_keeps_the_errors_other_headers(self, rf: RequestFactory) -> None:
        response = self.pass_through(
            rf.post("/api/v1/anything"), HttpResponseNotAllowed(["GET"])
        )

        self.assert_is_the_contracts_error(response, 405)
        assert response["Allow"] == "GET"

    def test_leaves_an_error_already_in_the_contracts_shape(
        self, rf: RequestFactory
    ) -> None:
        already_shaped = ErrorResponse(401, "Nobody is playing on this device")

        response = self.pass_through(rf.get("/api/v1/profile"), already_shaped)

        assert json.loads(response.content) == {
            "error": "Nobody is playing on this device"
        }

    def test_leaves_a_success_alone(self, rf: RequestFactory) -> None:
        response = self.pass_through(rf.get("/api/v1/anything"), HttpResponse("fine"))

        assert response.content == b"fine"

    def test_leaves_addresses_outside_the_api_alone(self, rf: RequestFactory) -> None:
        response = self.pass_through(
            rf.get("/admin/nothing"), HttpResponseNotFound("<h1>Not Found</h1>")
        )

        assert response.content == b"<h1>Not Found</h1>"

    def test_leaves_a_streaming_response_alone(self, rf: RequestFactory) -> None:
        streaming = StreamingHttpResponse(iter([b"partial"]), status=500)

        response = self.pass_through(rf.get("/api/v1/anything"), streaming)

        assert b"".join(response.streaming_content) == b"partial"

    @pytest.mark.parametrize(
        "path", ["/api/v1/no-such-call", "/api/v2/profile", "/api/"]
    )
    def test_an_address_that_doesnt_exist_is_a_contract_404(
        self, client: Client, path: str
    ) -> None:
        self.assert_is_the_contracts_error(client.get(path), 404)

    @pytest.mark.parametrize("path", ["/api/v1/docs", "/api/v1/openapi.json"])
    def test_ninjas_generated_documentation_is_off(
        self, client: Client, path: str
    ) -> None:
        self.assert_is_the_contracts_error(client.get(path), 404)

    def test_a_host_the_api_doesnt_answer_to_is_a_contract_400(
        self, client: Client
    ) -> None:
        response = client.get("/api/v1/anything", headers={"host": "evil.example"})

        self.assert_is_the_contracts_error(response, 400)
