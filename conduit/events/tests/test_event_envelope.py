from datetime import UTC, datetime, timedelta

import pytest
from django.utils import timezone

from conduit.events.services import EventEnvelope


class TestEventEnvelope:
    ANSWER = {
        "id": "evt_qp2ocBwjYsyAcfWVpdrhLZdf",
        "seq": 7,
        "at": "2026-12-17T18:31:04Z",
        "type": "answer",
        "skill": "math.multiply",
        "question": "7 × 8",
        "choices": ["54", "56", "63", "48"],
        "correct": "56",
        "picked": "54",
        "attempt": 1,
        "ms": 4210,
    }

    def test_reads_the_contracts_example(self) -> None:
        envelope = EventEnvelope(self.ANSWER)

        assert envelope.problem is None
        assert (envelope.id, envelope.seq, envelope.type) == (
            "evt_qp2ocBwjYsyAcfWVpdrhLZdf",
            7,
            "answer",
        )
        assert envelope.at == datetime(2026, 12, 17, 18, 31, 4, tzinfo=UTC)

    @pytest.mark.parametrize(
        "undeclared",
        [
            {"type": "power-up", "kind": "mushroom"},
            {"skill": "spelling.made-up-yesterday"},
            {"ms": "quite fast", "picked": ["two", "things"]},
            {"anything": {"nested": [1, 2, {"deep": None}]}},
        ],
    )
    def test_has_no_quarrel_with_data_nobody_declared(
        self, undeclared: dict[str, object]
    ) -> None:
        assert EventEnvelope({**self.ANSWER, **undeclared}).problem is None

    def test_trims_the_space_around_a_type(self) -> None:
        assert EventEnvelope({**self.ANSWER, "type": " level "}).type == "level"

    def test_takes_a_time_in_the_future_as_now(self) -> None:
        envelope = EventEnvelope({**self.ANSWER, "at": "2099-01-01T00:00:00Z"})

        assert envelope.problem is None
        assert abs(timezone.now() - envelope.at) < timedelta(seconds=5)

    @pytest.mark.parametrize("not_an_object", [None, 42, "an event", ["id", "seq"]])
    def test_an_event_has_to_be_an_object(self, not_an_object: object) -> None:
        assert EventEnvelope(not_an_object).problem == EventEnvelope.NOT_AN_OBJECT

    @pytest.mark.parametrize(
        ("field", "values", "problem"),
        [
            (
                "id",
                [None, 7, "seven", "run_qp2ocBwjYsyAcfWVpdrhLZdf"],
                EventEnvelope.BAD_ID,
            ),
            (
                "seq",
                [None, 0, -1, 7.0, 7.5, "7", True, 2_147_483_648],
                EventEnvelope.BAD_SEQ,
            ),
            (
                "at",
                [None, "yesterday", "2026-12-17", 1797532264],
                EventEnvelope.BAD_AT,
            ),
            ("type", [None, "", "   ", 7, ["answer"]], EventEnvelope.BAD_TYPE),
        ],
    )
    def test_says_which_of_the_four_things_it_needs_is_wrong(
        self, field: str, values: list[object], problem: str
    ) -> None:
        for value in values:
            assert EventEnvelope({**self.ANSWER, field: value}).problem == problem

    @pytest.mark.parametrize("field", ["id", "seq", "at", "type"])
    def test_says_which_of_the_four_things_it_needs_is_missing(
        self, field: str
    ) -> None:
        event = {name: value for name, value in self.ANSWER.items() if name != field}

        assert EventEnvelope(event).problem is not None
