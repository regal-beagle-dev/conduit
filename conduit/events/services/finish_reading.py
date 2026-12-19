from typing import Any


class FinishReading:
    OUTCOMES = ("won", "lost", "tied", "completed")

    def __init__(self, data: Any) -> None:
        self.data = data if isinstance(data, dict) else {}

    @property
    def outcome(self) -> str | None:
        outcome = self.data.get("outcome")
        return outcome if outcome in self.OUTCOMES else None

    @property
    def score(self) -> int | None:
        score = self.data.get("score")
        is_whole = isinstance(score, int) and not isinstance(score, bool)
        return score if is_whole else None
