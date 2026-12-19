from typing import Any


class FinishReading:
    WON = "won"
    OUTCOMES = (WON, "lost", "tied", "completed")

    def __init__(self, data: Any) -> None:
        self.data = data if isinstance(data, dict) else {}

    @property
    def outcome(self) -> str | None:
        outcome = self.data.get("outcome")
        return outcome if outcome in self.OUTCOMES else None

    @property
    def was_won(self) -> bool:
        return self.outcome == self.WON

    @property
    def score(self) -> int | None:
        return self._whole_number(self.data.get("score"))

    def stat(self, name: str) -> int | None:
        stats = self.data.get("stats")
        if not isinstance(stats, dict):
            return None
        return self._whole_number(stats.get(name))

    @staticmethod
    def _whole_number(value: Any) -> int | None:
        is_whole = isinstance(value, int) and not isinstance(value, bool)
        return value if is_whole else None
