from conduit.core.api import RouteResponses
from conduit.core.api.schemas import ErrorSchemaOutbound, ProfileSchemaInbound


class TestRouteResponses:
    def test_pairs_the_success_with_its_body_and_each_error_with_the_error_shape(
        self,
    ) -> None:
        responses = RouteResponses.of(200, ProfileSchemaInbound, errors=[401, 404])

        assert responses == {
            200: ProfileSchemaInbound,
            401: ErrorSchemaOutbound,
            404: ErrorSchemaOutbound,
        }

    def test_takes_a_success_with_no_body(self) -> None:
        assert RouteResponses.of(204, None, errors=[403]) == {
            204: None,
            403: ErrorSchemaOutbound,
        }

    def test_takes_a_route_that_documents_no_errors(self) -> None:
        assert RouteResponses.of(200, ProfileSchemaInbound, errors=[]) == {
            200: ProfileSchemaInbound
        }
