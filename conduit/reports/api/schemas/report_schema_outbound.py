from ninja import Schema
from pydantic import Field

from conduit.reports.api.schemas.game_report_schema_outbound import (
    GameReportSchemaOutbound,
)
from conduit.reports.api.schemas.skill_report_schema_outbound import (
    SkillReportSchemaOutbound,
)


class ReportSchemaOutbound(Schema):
    runs: int = Field(description="How many runs started in the period", examples=[14])
    seconds: int = Field(description="Time played across every game", examples=[5400])
    games: list[GameReportSchemaOutbound] = Field(
        description="One entry for each game played, by name"
    )
    skills: list[SkillReportSchemaOutbound] = Field(
        description="One entry for each skill answered. Empty for games just for fun"
    )
