import json
from collections import Counter, defaultdict
from statistics import median
from typing import Any

from conduit.reports.services.answer_reading import AnswerReading
from conduit.reports.services.missed_question import MissedQuestion


class SkillTally:
    MOST_MISSED_LISTED = 10

    def __init__(self, skill: str) -> None:
        self.skill = skill
        self.answers = 0
        self.correct = 0
        self.correct_ms: list[float] = []
        self.wrong_picks: defaultdict[str, Counter[str]] = defaultdict(Counter)

    def add(self, answer: AnswerReading) -> None:
        self.answers += 1
        if answer.is_correct:
            self.correct += 1
            if answer.ms is not None:
                self.correct_ms.append(answer.ms)
        elif answer.question is not None:
            as_text = json.dumps(answer.picked, sort_keys=True)
            self.wrong_picks[answer.question][as_text] += 1

    @property
    def percent_correct(self) -> int:
        return self._rounded(100 * self.correct / self.answers)

    @property
    def median_ms(self) -> int | None:
        if not self.correct_ms:
            return None
        return self._rounded(median(self.correct_ms))

    @property
    def missed(self) -> list[MissedQuestion]:
        missed = [
            MissedQuestion(question, picks.total(), self._most_picked(picks))
            for question, picks in self.wrong_picks.items()
        ]
        missed.sort(key=lambda each: (-each.times, each.question))
        return missed[: self.MOST_MISSED_LISTED]

    @staticmethod
    def _most_picked(picks: Counter[str]) -> Any:
        as_text = min(picks, key=lambda pick: (-picks[pick], pick))
        return json.loads(as_text)

    @staticmethod
    def _rounded(number: float) -> int:
        return int(number + 0.5)
