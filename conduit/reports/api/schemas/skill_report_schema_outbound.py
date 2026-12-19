from ninja import Schema
from pydantic import Field

from conduit.reports.api.schemas.missed_question_schema_outbound import (
    MissedQuestionSchemaOutbound,
)


class SkillReportSchemaOutbound(Schema):
    skill: str = Field(description="What was practised", examples=["math.multiply"])
    answers: int = Field(
        description="How many questions were answered, counting first tries only",
        examples=[120],
    )
    percentCorrect: int = Field(
        alias="percent_correct",
        description="How many of those first tries were right, out of 100",
        examples=[80],
    )
    medianMs: int | None = Field(
        alias="median_ms",
        description="The middle time of the right first tries, in milliseconds",
        examples=[3900],
    )
    missed: list[MissedQuestionSchemaOutbound] = Field(
        description="Up to ten questions missed most on the first try"
    )
