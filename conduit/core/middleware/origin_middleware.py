from django.conf import settings
from django.http import HttpRequest, HttpResponse

from conduit.core.errors import ErrorResponse
from conduit.core.middleware.api_middleware import ApiMiddleware


class OriginMiddleware(ApiMiddleware):
    READS = frozenset({"GET", "HEAD", "OPTIONS"})

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if self._is_write_from_another_site(request):
            return ErrorResponse(403)
        return self.get_response(request)

    def _is_write_from_another_site(self, request: HttpRequest) -> bool:
        return (
            self.is_api_request(request)
            and request.method not in self.READS
            and request.headers.get("Origin") != settings.ARCADE_ORIGIN.rstrip("/")
        )
