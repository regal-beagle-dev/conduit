from typing import Any

from conduit.events.services import AnswerReading
from conduit.reports.services import MissedQuestion, SkillTally


class TestSkillTally:
    @staticmethod
    def right(ms: Any = 4000, question: str = "7 × 8") -> AnswerReading:
        return AnswerReading(
            {"question": question, "correct": "56", "picked": "56", "ms": ms}
        )

    @staticmethod
    def wrong(
        picked: Any = "54", question: Any = "7 × 8", ms: Any = 4000
    ) -> AnswerReading:
        return AnswerReading(
            {"question": question, "correct": "56", "picked": picked, "ms": ms}
        )

    @staticmethod
    def tally_of(*answers: AnswerReading) -> SkillTally:
        tally = SkillTally("math.multiply")
        for answer in answers:
            tally.add(answer)
        return tally

    def test_keeps_the_skills_name(self) -> None:
        assert SkillTally("math.multiply").skill == "math.multiply"

    def test_counts_every_answer_and_the_share_that_were_right(self) -> None:
        tally = self.tally_of(*[self.right()] * 4, self.wrong())

        assert tally.answers == 5
        assert tally.percent_correct == 80

    def test_percent_correct_is_rounded_to_the_nearest_whole_number(self) -> None:
        assert self.tally_of(self.right(), *[self.wrong()] * 2).percent_correct == 33
        assert self.tally_of(*[self.right()] * 2, self.wrong()).percent_correct == 67

    def test_percent_correct_rounds_a_half_up(self) -> None:
        assert self.tally_of(self.right(), *[self.wrong()] * 7).percent_correct == 13
        assert (
            self.tally_of(*[self.right()] * 5, *[self.wrong()] * 3).percent_correct
            == 63
        )

    def test_every_answer_wrong_is_zero_percent(self) -> None:
        assert self.tally_of(self.wrong(), self.wrong()).percent_correct == 0

    def test_the_median_is_the_middle_time_so_one_long_pause_doesnt_skew_it(
        self,
    ) -> None:
        tally = self.tally_of(self.right(3000), self.right(600_000), self.right(1000))

        assert tally.median_ms == 3000

    def test_the_median_counts_only_right_answers(self) -> None:
        tally = self.tally_of(self.right(3000), self.wrong(ms=1), self.wrong(ms=2))

        assert tally.median_ms == 3000

    def test_the_median_of_an_even_number_is_halfway_between_rounded_up(self) -> None:
        assert self.tally_of(self.right(1000), self.right(1001)).median_ms == 1001
        assert self.tally_of(self.right(1000), self.right(2000)).median_ms == 1500

    def test_there_is_no_median_until_an_answer_is_right(self) -> None:
        assert self.tally_of(self.wrong()).median_ms is None

    def test_a_right_answer_with_no_usable_time_is_right_but_not_timed(self) -> None:
        tally = self.tally_of(self.right("fast"), self.right(3000), self.right(None))

        assert tally.percent_correct == 100
        assert tally.median_ms == 3000

    def test_lists_each_missed_question_with_how_often_and_the_usual_wrong_pick(
        self,
    ) -> None:
        tally = self.tally_of(
            self.wrong("54"), self.wrong("63"), self.wrong("54"), self.right()
        )

        assert tally.missed == [MissedQuestion("7 × 8", 3, "54")]

    def test_missed_questions_come_most_missed_first_then_by_name(self) -> None:
        tally = self.tally_of(
            self.wrong(question="9 × 9"),
            self.wrong(question="6 × 7"),
            self.wrong(question="8 × 8"),
            self.wrong(question="8 × 8"),
        )

        assert [each.question for each in tally.missed] == ["8 × 8", "6 × 7", "9 × 9"]
        assert [each.times for each in tally.missed] == [2, 1, 1]

    def test_lists_no_more_than_the_ten_most_missed(self) -> None:
        answers = [
            self.wrong(question=f"{number} × 2")
            for number in range(1, 13)
            for _ in range(number)
        ]

        missed = self.tally_of(*answers).missed

        assert len(missed) == 10
        assert missed[0] == MissedQuestion("12 × 2", 12, "54")
        assert missed[-1] == MissedQuestion("3 × 2", 3, "54")

    def test_most_picked_is_null_when_time_ran_out_most_often(self) -> None:
        tally = self.tally_of(self.wrong(None), self.wrong(None), self.wrong("54"))

        assert tally.missed == [MissedQuestion("7 × 8", 3, None)]

    def test_most_picked_is_given_back_as_the_kind_of_json_it_was(self) -> None:
        assert self.tally_of(self.wrong(54)).missed[0].most_picked == 54
        assert self.tally_of(self.wrong([5, 4])).missed[0].most_picked == [5, 4]

    def test_a_tie_for_most_picked_goes_to_the_same_pick_every_time(self) -> None:
        one_way = self.tally_of(self.wrong("63"), self.wrong("54"))
        the_other = self.tally_of(self.wrong("54"), self.wrong("63"))

        assert one_way.missed[0].most_picked == the_other.missed[0].most_picked

    def test_a_miss_with_no_question_counts_but_isnt_listed(self) -> None:
        tally = self.tally_of(self.wrong(question=None), self.right())

        assert tally.percent_correct == 50
        assert tally.missed == []

    def test_a_right_answer_is_never_listed_as_missed(self) -> None:
        assert self.tally_of(self.right(), self.right()).missed == []
