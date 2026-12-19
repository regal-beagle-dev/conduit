import pytest
from django.http import HttpResponse
from django.test import Client, RequestFactory
from pytest_django import Settings

from conduit.core.middleware import HealthzMiddleware


class TestHealthzMiddleware:
    POD_ADDRESS = "10.42.0.17"

    @pytest.mark.django_db
    def test_answers_a_probe_that_calls_the_pod_by_its_address(
        self, client: Client, settings: Settings
    ) -> None:
        assert self.POD_ADDRESS not in settings.ALLOWED_HOSTS

        response = client.get("/healthz", headers={"host": f"{self.POD_ADDRESS}:8080"})

        assert response.status_code == 200

    def test_every_other_address_still_has_its_host_checked(
        self, client: Client
    ) -> None:
        response = client.get(
            "/api/v1/anything", headers={"host": f"{self.POD_ADDRESS}:8080"}
        )

        assert response.status_code == 400

    @pytest.mark.parametrize(
        "path", ["/healthz/", "/healthz/extra", "/api/v1/healthz", "/"]
    )
    def test_passes_every_other_address_on(self, rf: RequestFactory, path: str) -> None:
        from_the_next_layer = HttpResponse("from the next layer")
        middleware = HealthzMiddleware(lambda _: from_the_next_layer)

        assert middleware(rf.get(path)) is from_the_next_layer
