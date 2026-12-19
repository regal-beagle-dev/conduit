from typing import Any

from django.http import HttpRequest, HttpResponse
from django.views import View

from conduit.core.errors import ErrorResponse
from conduit.core.probes import DatabaseProbe


class HealthzView(View):
    http_method_names = ["get", "head"]

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        response = super().dispatch(request, *args, **kwargs)
        response["Cache-Control"] = "no-store"
        # CommonMiddleware would set this, but HealthzMiddleware answers ahead of it.
        response["Content-Length"] = str(len(response.content))
        return response

    def get(self, request: HttpRequest) -> HttpResponse:
        if DatabaseProbe().is_reachable():
            return HttpResponse(status=200, content_type="text/plain")
        return ErrorResponse(503, "The database can't be reached")

    def http_method_not_allowed(
        self, request: HttpRequest, *args: Any, **kwargs: Any
    ) -> HttpResponse:
        response = ErrorResponse(405)
        response["Allow"] = ", ".join(name.upper() for name in self.http_method_names)
        return response
