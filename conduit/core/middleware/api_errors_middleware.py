from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from conduit.core.errors import ErrorResponse


class ApiErrorsMiddleware:
    API_PREFIX = "/api/"
    JSON = "application/json"

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        if self._is_unshaped_api_error(request, response):
            self._reshape(response)
        return response

    def _is_unshaped_api_error(
        self, request: HttpRequest, response: HttpResponse
    ) -> bool:
        return (
            request.path_info.startswith(self.API_PREFIX)
            and response.status_code >= 400
            and not response.streaming
            and not response.get("Content-Type", "").startswith(self.JSON)
        )

    @staticmethod
    def _reshape(response: HttpResponse) -> None:
        shaped = ErrorResponse(response.status_code)
        response.content = shaped.content
        response["Content-Type"] = shaped["Content-Type"]
        response["Content-Length"] = str(len(response.content))
