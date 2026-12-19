from typing import Any

from ninja import Schema
from pydantic import Field


class EventBatchSchemaInbound(Schema):
    events: list[Any] = Field(
        description=(
            "Up to 100 events, in any order. Each needs an id, a seq, an at and a "
            "type. Everything else in an event is kept exactly as it was sent"
        ),
        examples=[
            [
                {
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
            ]
        ],
        json_schema_extra={"maxItems": 100},
    )
