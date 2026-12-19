from datetime import UTC, datetime
from typing import Annotated

import pytest
from pydantic import BaseModel, BeforeValidator, ValidationError

from conduit.core.times import InboundTime


class TestInboundTime:
    @pytest.fixture
    def model(self) -> type[BaseModel]:
        class Stamped(BaseModel):
            at: Annotated[datetime, BeforeValidator(InboundTime.validate)]

        return Stamped

    def test_gives_a_schema_the_time_in_utc(self, model: type[BaseModel]) -> None:
        stamped = model(at="2026-12-17T20:30:00.250+02:00")

        assert stamped.at == datetime(2026, 12, 17, 18, 30, 0, 250_000, tzinfo=UTC)

    @pytest.mark.parametrize("not_a_time", ["soon", "2026-12-17", 1797532200, None])
    def test_tells_pydantic_what_kind_of_problem_it_is(
        self, model: type[BaseModel], not_a_time: object
    ) -> None:
        with pytest.raises(ValidationError) as refusal:
            model(at=not_a_time)

        assert refusal.value.errors()[0]["type"] == InboundTime.ERROR_TYPE
