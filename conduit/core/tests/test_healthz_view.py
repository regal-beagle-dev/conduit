import json

import pytest
from django.http import HttpRequest, HttpResponse
from django.test import RequestFactory

from conduit.core.probes import DatabaseProbe
from conduit.core.views import HealthzView


class TestHealthzView:
    @staticmethod
    def respond_to(request: HttpRequest) -> HttpResponse:
        return HealthzView.as_view()(request)

    @pytest.fixture
    def unreachable_database(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(DatabaseProbe, "is_reachable", lambda self: False)

    @pytest.mark.django_db
    def test_is_200_with_no_body_when_the_database_answers(
        self, rf: RequestFactory
    ) -> None:
        response = self.respond_to(rf.get("/healthz"))

        assert response.status_code == 200
        assert response.content == b""
        assert response["Content-Length"] == "0"

    @pytest.mark.usefixtures("unreachable_database")
    def test_is_503_when_the_database_cant_be_reached(self, rf: RequestFactory) -> None:
        response = self.respond_to(rf.get("/healthz"))

        assert response.status_code == 503
        assert json.loads(response.content) == {
            "error": "The database can't be reached"
        }
        assert int(response["Content-Length"]) == len(response.content)

    @pytest.mark.django_db
    def test_is_never_cached(self, rf: RequestFactory) -> None:
        assert self.respond_to(rf.get("/healthz"))["Cache-Control"] == "no-store"

    @pytest.mark.django_db
    def test_answers_head_like_get(self, rf: RequestFactory) -> None:
        response = self.respond_to(rf.head("/healthz"))

        assert response.status_code == 200
        assert response.content == b""

    @pytest.mark.parametrize("method", ["post", "put", "patch", "delete", "options"])
    def test_takes_only_get_and_head(self, rf: RequestFactory, method: str) -> None:
        response = self.respond_to(getattr(rf, method)("/healthz"))

        assert response.status_code == 405
        assert response["Allow"] == "GET, HEAD"
        assert "error" in json.loads(response.content)
