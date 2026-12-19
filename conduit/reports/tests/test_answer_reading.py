from typing import Any

import pytest

from conduit.reports.services import AnswerReading


class TestAnswerReading:
    CONTRACTS_EXAMPLE = {
        "skill": "math.multiply",
        "question": "7 × 8",
        "choices": ["54", "56", "63", "48"],
        "correct": "56",
        "picked": "54",
        "attempt": 1,
        "ms": 4210,
    }

    @classmethod
    def answer(cls, **changes: Any) -> AnswerReading:
        return AnswerReading({**cls.CONTRACTS_EXAMPLE, **changes})

    @classmethod
    def answer_without(cls, field: str) -> AnswerReading:
        data = {**cls.CONTRACTS_EXAMPLE}
        del data[field]
        return AnswerReading(data)

    def test_reads_the_contracts_example(self) -> None:
        answer = self.answer()

        assert answer.skill == "math.multiply"
        assert answer.question == "7 × 8"
        assert answer.picked == "54"
        assert answer.ms == 4210
        assert answer.counts
        assert not answer.is_correct

    def test_a_first_try_with_a_skill_and_a_right_answer_counts(self) -> None:
        assert self.answer().counts

    @pytest.mark.parametrize("skill", ["", "   ", 7, None, ["math.multiply"]])
    def test_an_answer_whose_skill_isnt_a_name_doesnt_count(
        self, skill: object
    ) -> None:
        answer = self.answer(skill=skill)

        assert answer.skill is None
        assert not answer.counts

    @pytest.mark.parametrize("attempt", [2, 3, 0, "1", True, None])
    def test_only_a_first_try_counts(self, attempt: object) -> None:
        assert not self.answer(attempt=attempt).counts

    @pytest.mark.parametrize("field", ["skill", "attempt", "correct"])
    def test_an_answer_missing_what_it_is_judged_by_doesnt_count(
        self, field: str
    ) -> None:
        assert not self.answer_without(field).counts

    def test_an_answer_whose_right_choice_is_null_doesnt_count(self) -> None:
        assert not self.answer(correct=None).counts

    def test_picking_the_right_choice_is_correct(self) -> None:
        assert self.answer(picked="56").is_correct

    def test_choices_can_be_any_json_as_long_as_they_match(self) -> None:
        assert self.answer(correct=56, picked=56).is_correct
        assert self.answer(correct=[7, 8], picked=[7, 8]).is_correct

    def test_picking_another_choice_is_a_miss(self) -> None:
        assert not self.answer(picked="54").is_correct

    def test_running_out_of_time_is_a_miss_that_still_counts(self) -> None:
        answer = self.answer(picked=None)

        assert answer.counts
        assert not answer.is_correct

    def test_an_answer_with_no_pick_is_a_miss(self) -> None:
        assert not self.answer_without("picked").is_correct

    def test_an_answer_with_no_pick_and_no_right_choice_isnt_correct(self) -> None:
        assert not AnswerReading({}).is_correct
        assert not self.answer(picked=None, correct=None).is_correct

    @pytest.mark.parametrize("ms", [4210, 0, 4210.5])
    def test_reads_a_time_that_is_a_number_from_zero_up(self, ms: float) -> None:
        assert self.answer(ms=ms).ms == ms

    @pytest.mark.parametrize("ms", [-1, "4210", True, None, [4210]])
    def test_any_other_time_reads_as_none(self, ms: object) -> None:
        assert self.answer(ms=ms).ms is None

    @pytest.mark.parametrize("question", [78, None, ["7 × 8"]])
    def test_a_question_that_isnt_text_reads_as_none(self, question: object) -> None:
        assert self.answer(question=question).question is None

    @pytest.mark.parametrize("data", [None, "answer", 7, ["skill", "math.add"]])
    def test_data_that_isnt_an_object_doesnt_count(self, data: object) -> None:
        assert not AnswerReading(data).counts
