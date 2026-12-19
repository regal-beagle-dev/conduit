from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from conduit.core.views import HealthzView


class HealthzMiddleware:
    PATH = "/healthz"

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response
        self.healthz = HealthzView.as_view()

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.path_info == self.PATH:
            return self.healthz(request)
        return self.get_response(request)
