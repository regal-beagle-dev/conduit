from django.core.exceptions import RequestDataTooBig
from django.http import Http404, HttpRequest
from ninja import NinjaAPI
from ninja.errors import HttpError, ValidationError

from conduit.core.errors.api_error import ApiError
from conduit.core.errors.error_response import ErrorResponse
from conduit.core.errors.validation_sentence import ValidationSentence


class ErrorHandlers:
    NINJAS_STATUS_FOR_AN_UNREADABLE_BODY = 400

    def __init__(self, api: NinjaAPI) -> None:
        self.api = api

    def install(self) -> None:
        self.api.add_exception_handler(ApiError, self.api_error)
        self.api.add_exception_handler(HttpError, self.ninja_error)
        self.api.add_exception_handler(Http404, self.not_found)
        self.api.add_exception_handler(ValidationError, self.invalid_request)
        self.api.add_exception_handler(RequestDataTooBig, self.too_big)

    @staticmethod
    def api_error(request: HttpRequest, error: ApiError) -> ErrorResponse:
        response = ErrorResponse(error.status, error.message)
        if error.retry_after is not None:
            response["Retry-After"] = str(error.retry_after)
        return response

    @classmethod
    def ninja_error(cls, request: HttpRequest, error: HttpError) -> ErrorResponse:
        if error.status_code == cls.NINJAS_STATUS_FOR_AN_UNREADABLE_BODY:
            return ErrorResponse(422, ValidationSentence.NOT_JSON)
        return ErrorResponse(error.status_code)

    @staticmethod
    def not_found(request: HttpRequest, error: Http404) -> ErrorResponse:
        return ErrorResponse(404)

    @staticmethod
    def invalid_request(request: HttpRequest, error: ValidationError) -> ErrorResponse:
        return ErrorResponse(422, str(ValidationSentence(error.errors)))

    @staticmethod
    def too_big(request: HttpRequest, error: RequestDataTooBig) -> ErrorResponse:
        return ErrorResponse(413)
