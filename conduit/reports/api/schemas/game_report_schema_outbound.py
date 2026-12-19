from ninja import Schema
from pydantic import Field


class GameReportSchemaOutbound(Schema):
    game: str = Field(description="The game's folder name", examples=["tic-tac-toe"])
    runs: int = Field(description="How many times it was played", examples=[8])
    seconds: int = Field(
        description="Time played: each run from its start to its last event",
        examples=[1200],
    )
    won: int = Field(description="Complete runs that were won", examples=[5])
    lost: int = Field(description="Complete runs that were lost", examples=[2])
    tied: int = Field(description="Complete runs that were tied", examples=[1])
    completed: int = Field(
        description="Complete runs of a game that isn't won or lost", examples=[0]
    )
    incomplete: int = Field(description="Runs with an event missing", examples=[0])
    abandoned: int = Field(
        description="Runs with no finish and 30 minutes of silence", examples=[0]
    )
    bestScore: int | None = Field(
        alias="best_score",
        description="The highest score of a complete run, or null if none had one",
        examples=[1200],
    )
