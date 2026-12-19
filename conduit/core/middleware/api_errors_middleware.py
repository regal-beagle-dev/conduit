from django.http import HttpRequest, HttpResponse

from conduit.core.errors import ErrorResponse
from conduit.core.middleware.api_middleware import ApiMiddleware


class ApiErrorsMiddleware(ApiMiddleware):
    JSON = "application/json"

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        if self._is_unshaped_api_error(request, response):
            self._reshape(response)
        return response

    def _is_unshaped_api_error(
        self, request: HttpRequest, response: HttpResponse
    ) -> bool:
        return (
            self.is_api_request(request)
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
