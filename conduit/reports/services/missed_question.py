from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MissedQuestion:
    question: str
    times: int
    most_picked: Any
