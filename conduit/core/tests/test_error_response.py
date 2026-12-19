import json

import pytest

from conduit.core.errors import ErrorResponse


class TestErrorResponse:
    CONTRACT_STATUSES = (401, 403, 404, 413, 422, 429)

    def test_is_a_status_code_and_one_sentence(self) -> None:
        response = ErrorResponse(404, "No such player")

        assert response.status_code == 404
        assert response["Content-Type"] == "application/json"
        assert json.loads(response.content) == {"error": "No such player"}

    @pytest.mark.parametrize("status", CONTRACT_STATUSES)
    def test_has_a_sentence_for_every_status_in_the_contract(self, status: int) -> None:
        sentence = json.loads(ErrorResponse(status).content)["error"]

        assert sentence
        assert sentence != ErrorResponse.FALLBACK_MESSAGE

    def test_falls_back_for_a_status_it_has_no_sentence_for(self) -> None:
        response = ErrorResponse(418)

        assert response.status_code == 418
        assert json.loads(response.content) == {"error": ErrorResponse.FALLBACK_MESSAGE}
