from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from conduit.core.api.schemas import SessionSchemaInbound
from conduit.core.times import InboundTime


class TestSessionSchemaInbound:
    BODY = {
        "device": "dev_543a2xEDC0lLkBu47wi09qTJ",
        "player": "plr_2EPRDw3pe1X3GnxBfUpHgo30",
        "startedAt": "2026-12-17T18:29:40Z",
    }

    def test_takes_the_contracts_example(self) -> None:
        session = SessionSchemaInbound(**self.BODY)

        assert session.device == self.BODY["device"]
        assert session.player == self.BODY["player"]
        assert session.startedAt == datetime(2026, 12, 17, 18, 29, 40, tzinfo=UTC)

    def test_takes_the_time_the_way_javascript_writes_it(self) -> None:
        session = SessionSchemaInbound(
            **{**self.BODY, "startedAt": "2026-12-17T18:29:40.250Z"}
        )

        assert session.startedAt == datetime(
            2026, 12, 17, 18, 29, 40, 250_000, tzinfo=UTC
        )

    @pytest.mark.parametrize("missing", ["device", "player", "startedAt"])
    def test_needs_every_field(self, missing: str) -> None:
        body = {name: value for name, value in self.BODY.items() if name != missing}

        with pytest.raises(ValidationError) as refusal:
            SessionSchemaInbound(**body)

        assert refusal.value.errors()[0]["type"] == "missing"

    @pytest.mark.parametrize("not_a_time", ["a while ago", "2026-12-17", 1797532180])
    def test_refuses_a_start_that_isnt_an_iso_time(self, not_a_time: object) -> None:
        with pytest.raises(ValidationError) as refusal:
            SessionSchemaInbound(**{**self.BODY, "startedAt": not_a_time})

        assert refusal.value.errors()[0]["type"] == InboundTime.ERROR_TYPE
