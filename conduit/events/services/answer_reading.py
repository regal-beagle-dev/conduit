from typing import Any


class AnswerReading:
    def __init__(self, data: Any) -> None:
        self.data = data if isinstance(data, dict) else {}

    @property
    def skill(self) -> str | None:
        skill = self.data.get("skill")
        return skill if isinstance(skill, str) and skill.strip() else None

    @property
    def is_first_try(self) -> bool:
        attempt = self.data.get("attempt")
        return attempt == 1 and not isinstance(attempt, bool)

    @property
    def can_be_judged(self) -> bool:
        return self.data.get("correct") is not None

    @property
    def counts(self) -> bool:
        return self.skill is not None and self.is_first_try and self.can_be_judged

    @property
    def picked(self) -> Any:
        return self.data.get("picked")

    @property
    def is_correct(self) -> bool:
        return self.picked is not None and self.picked == self.data.get("correct")

    @property
    def ms(self) -> float | None:
        ms = self.data.get("ms")
        is_a_number = isinstance(ms, int | float) and not isinstance(ms, bool)
        return ms if is_a_number and ms >= 0 else None

    @property
    def question(self) -> str | None:
        question = self.data.get("question")
        return question if isinstance(question, str) else None
