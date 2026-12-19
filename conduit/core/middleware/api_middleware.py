from collections.abc import Callable

from django.http import HttpRequest, HttpResponse


class ApiMiddleware:
    API_PREFIX = "/api/"

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def is_api_request(self, request: HttpRequest) -> bool:
        return request.path_info.startswith(self.API_PREFIX)
