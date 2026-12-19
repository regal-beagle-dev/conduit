from django.http import Http404, HttpRequest
from ninja import NinjaAPI
from ninja.errors import HttpError, ValidationError

from conduit.core.errors.api_error import ApiError
from conduit.core.errors.error_response import ErrorResponse


class ErrorHandlers:
    def __init__(self, api: NinjaAPI) -> None:
        self.api = api

    def install(self) -> None:
        self.api.add_exception_handler(ApiError, self.api_error)
        self.api.add_exception_handler(HttpError, self.ninja_error)
        self.api.add_exception_handler(Http404, self.not_found)
        self.api.add_exception_handler(ValidationError, self.invalid_request)

    @staticmethod
    def api_error(request: HttpRequest, error: ApiError) -> ErrorResponse:
        return ErrorResponse(error.status, error.message)

    @staticmethod
    def ninja_error(request: HttpRequest, error: HttpError) -> ErrorResponse:
        return ErrorResponse(error.status_code)

    @staticmethod
    def not_found(request: HttpRequest, error: Http404) -> ErrorResponse:
        return ErrorResponse(404)

    @staticmethod
    def invalid_request(request: HttpRequest, error: ValidationError) -> ErrorResponse:
        return ErrorResponse(422)
