from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from conduit.core.times import InboundTime
from conduit.saves.api.schemas import SaveSchemaInbound


class TestSaveSchemaInbound:
    BODY = {
        "session": "ses_gia2h14tN0X6W5tQHHZjDGyu",
        "savedAt": "2026-12-17T18:40:00Z",
        "data": {"chapter": "bridge"},
    }

    def test_takes_the_contracts_example(self) -> None:
        save = SaveSchemaInbound(**self.BODY)

        assert (save.session, save.savedAt, save.data) == (
            "ses_gia2h14tN0X6W5tQHHZjDGyu",
            datetime(2026, 12, 17, 18, 40, 0, tzinfo=UTC),
            {"chapter": "bridge"},
        )

    @pytest.mark.parametrize("anything", [None, 0, False, "", [], {}, [1, {"a": None}]])
    def test_takes_any_json_as_data(self, anything: object) -> None:
        assert SaveSchemaInbound(**{**self.BODY, "data": anything}).data == anything

    @pytest.mark.parametrize("missing", ["session", "savedAt", "data"])
    def test_needs_every_field(self, missing: str) -> None:
        body = {name: value for name, value in self.BODY.items() if name != missing}

        with pytest.raises(ValidationError) as refusal:
            SaveSchemaInbound(**body)

        assert refusal.value.errors()[0]["type"] == "missing"

    def test_refuses_a_time_that_isnt_iso(self) -> None:
        with pytest.raises(ValidationError) as refusal:
            SaveSchemaInbound(**{**self.BODY, "savedAt": "just now"})

        assert refusal.value.errors()[0]["type"] == InboundTime.ERROR_TYPE
