from typing import Any

import pytest
from django.conf import settings
from django.test import Client


class TestArcadeApi:
    SPEC = "/api/v1/openapi.json"
    PAGE = "/api/v1/docs"
    ROUTES = {
        ("put", "/api/v1/devices/{device_id}"): "join_device",
        ("get", "/api/v1/devices"): "list_devices",
        ("patch", "/api/v1/devices/{device_id}"): "name_device",
        ("get", "/api/v1/players"): "list_players",
        ("post", "/api/v1/players"): "add_player",
        ("patch", "/api/v1/players/{player_id}"): "change_player",
        ("get", "/api/v1/profile"): "show_profile",
        ("put", "/api/v1/profile"): "start_playing",
        ("delete", "/api/v1/profile"): "stop_playing",
        ("put", "/api/v1/sessions/{session_id}"): "record_session",
        ("put", "/api/v1/runs/{run_id}"): "record_run",
        ("post", "/api/v1/runs/{run_id}/events"): "record_events",
        (
            "put",
            "/api/v1/players/{player_id}/games/{game}/saves/{save_id}",
        ): "write_save",
        (
            "get",
            "/api/v1/players/{player_id}/games/{game}/saves/current",
        ): "read_current_save",
        ("get", "/api/v1/players/{player_id}/report"): "read_report",
        ("get", "/api/v1/games/{game}/leaders"): "list_leaders",
        ("get", "/api/v1/players/{player_id}/items"): "list_items",
        ("put", "/api/v1/players/{player_id}/items/{item}"): "buy_item",
        ("post", "/api/v1/pin"): "check_pin",
        ("get", "/api/v1/settings"): "read_settings",
        ("patch", "/api/v1/settings"): "change_settings",
        ("get", "/api/v1/games/{game}/settings"): "read_game_settings",
        ("patch", "/api/v1/games/{game}/settings"): "change_game_settings",
        ("get", "/api/v1/players/{player_id}/settings"): "read_player_settings",
        ("patch", "/api/v1/players/{player_id}/settings"): "change_player_settings",
        (
            "get",
            "/api/v1/players/{player_id}/games/{game}/settings",
        ): "read_player_game_settings",
        (
            "patch",
            "/api/v1/players/{player_id}/games/{game}/settings",
        ): "change_player_game_settings",
    }
    WRITES = ("put", "post", "patch", "delete")
    ERROR_SHAPE = "#/components/schemas/ErrorSchemaOutbound"

    @pytest.fixture
    def spec(self, client: Client) -> dict[str, Any]:
        return client.get(self.SPEC).json()

    @pytest.fixture
    def routes(self, spec: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
        return {
            (method, path): route
            for path, methods in spec["paths"].items()
            for method, route in methods.items()
        }

    def test_describes_itself_to_anyone_who_asks(self, client: Client) -> None:
        response = client.get(self.SPEC)

        assert response.status_code == 200
        assert response["Content-Type"].startswith("application/json")
        assert response.json()["openapi"].startswith("3.")
        assert response.json()["info"]["title"] == "conduit"

    def test_serves_a_page_for_reading_the_description(self, client: Client) -> None:
        response = client.get(self.PAGE)

        assert response.status_code == 200
        assert response["Content-Type"].startswith("text/html")
        assert self.SPEC in response.content.decode()

    def test_points_readers_at_the_contract(self, spec: dict[str, Any]) -> None:
        assert "docs/api.md" in spec["info"]["description"]

    def test_lists_exactly_the_routes_that_are_built(
        self, routes: dict[tuple[str, str], dict[str, Any]]
    ) -> None:
        assert set(routes) == set(self.ROUTES)

    def test_names_each_route_after_its_function(
        self, routes: dict[tuple[str, str], dict[str, Any]]
    ) -> None:
        named = {key: route["operationId"] for key, route in routes.items()}

        assert named == self.ROUTES

    def test_gives_every_route_a_summary_and_a_tag(
        self, routes: dict[tuple[str, str], dict[str, Any]]
    ) -> None:
        for route in routes.values():
            assert route["summary"].strip()
            assert len(route["tags"]) == 1

    def test_describes_the_devices_cookie(self, spec: dict[str, Any]) -> None:
        assert spec["components"]["securitySchemes"] == {
            "DeviceAuth": {
                "type": "apiKey",
                "in": "cookie",
                "name": settings.DEVICE_COOKIE_NAME,
            }
        }

    def test_says_every_route_but_joining_needs_the_cookie(
        self, routes: dict[tuple[str, str], dict[str, Any]]
    ) -> None:
        for key, route in routes.items():
            if self.ROUTES[key] == "join_device":
                assert "security" not in route
                assert "401" not in route["responses"]
            else:
                assert route["security"] == [{"DeviceAuth": []}]
                assert "401" in route["responses"]

    def test_says_every_write_can_be_refused_from_another_site(
        self, routes: dict[tuple[str, str], dict[str, Any]]
    ) -> None:
        for (method, _), route in routes.items():
            assert ("403" in route["responses"]) == (method in self.WRITES)

    def test_documents_every_error_in_the_contracts_shape(
        self, routes: dict[tuple[str, str], dict[str, Any]]
    ) -> None:
        for route in routes.values():
            errors = {
                status: answer
                for status, answer in route["responses"].items()
                if status.startswith("4")
            }
            assert errors
            for answer in errors.values():
                shape = answer["content"]["application/json"]["schema"]
                assert shape == {"$ref": self.ERROR_SHAPE}
