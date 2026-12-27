from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class HeldItem:
    WON = "won"
    GIVEN = "given"
    BOUGHT = "bought"

    item: str
    at: datetime
    how: str
    game: str | None = None
    note: str | None = None
    cost: int | None = None
