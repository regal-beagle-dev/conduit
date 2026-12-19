import pytest

from conduit.reports.services import FinishReading


class TestFinishReading:
    @pytest.mark.parametrize("outcome", ["won", "lost", "tied", "completed"])
    def test_reads_each_outcome_the_contract_names(self, outcome: str) -> None:
        assert FinishReading({"outcome": outcome}).outcome == outcome

    @pytest.mark.parametrize("outcome", ["drew", "Won", "", 1, None, ["won"], {}])
    def test_any_other_outcome_reads_as_none(self, outcome: object) -> None:
        assert FinishReading({"outcome": outcome}).outcome is None

    def test_a_finish_with_no_outcome_reads_as_none(self) -> None:
        assert FinishReading({}).outcome is None

    @pytest.mark.parametrize("score", [1200, 0, -5])
    def test_reads_a_score_that_is_a_whole_number(self, score: int) -> None:
        assert FinishReading({"score": score}).score == score

    @pytest.mark.parametrize("score", [12.5, "1200", True, None, [1200]])
    def test_any_other_score_reads_as_none(self, score: object) -> None:
        assert FinishReading({"score": score}).score is None

    def test_a_finish_with_no_score_reads_as_none(self) -> None:
        assert FinishReading({"outcome": "won"}).score is None

    @pytest.mark.parametrize("data", [None, "won", 7, ["outcome", "won"]])
    def test_data_that_isnt_an_object_reads_as_nothing(self, data: object) -> None:
        finish = FinishReading(data)

        assert finish.outcome is None
        assert finish.score is None
