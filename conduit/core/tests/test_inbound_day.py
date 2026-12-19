from datetime import date
from typing import Annotated

import pytest
from pydantic import BaseModel, BeforeValidator, ValidationError

from conduit.core.times import InboundDay


class TestInboundDay:
    @pytest.fixture
    def model(self) -> type[BaseModel]:
        class Dated(BaseModel):
            day: Annotated[date, BeforeValidator(InboundDay.validate)]

        return Dated

    @pytest.mark.parametrize("written", ["2026-12-17", "20261217", "2026-W51-4"])
    def test_gives_a_schema_the_day_however_iso_8601_writes_it(
        self, model: type[BaseModel], written: str
    ) -> None:
        assert model(day=written).day == date(2026, 12, 17)

    @pytest.mark.parametrize(
        "not_a_day",
        [
            "yesterday",
            "",
            "0",
            "86400",
            "2026-02-30",
            "2026-12-17T00:00:00Z",
            " 2026-12-17",
            20261217,
            None,
        ],
    )
    def test_tells_pydantic_what_kind_of_problem_it_is(
        self, model: type[BaseModel], not_a_day: object
    ) -> None:
        with pytest.raises(ValidationError) as refusal:
            model(day=not_a_day)

        assert refusal.value.errors()[0]["type"] == InboundDay.ERROR_TYPE
