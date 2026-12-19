import pytest

from conduit.events.services import FinishReading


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

    def test_only_a_finish_whose_outcome_is_won_was_won(self) -> None:
        assert FinishReading({"outcome": "won"}).was_won
        assert not FinishReading({"outcome": "lost"}).was_won
        assert not FinishReading({"outcome": "completed"}).was_won
        assert not FinishReading({}).was_won

    @pytest.mark.parametrize("goblins", [12, 0, -3])
    def test_reads_a_stat_that_is_a_whole_number(self, goblins: int) -> None:
        finish = FinishReading({"stats": {"goblins": goblins, "keys": 2}})

        assert finish.stat("goblins") == goblins

    @pytest.mark.parametrize("goblins", [1.5, "12", True, None, [12], {"n": 12}])
    def test_a_stat_that_isnt_a_whole_number_reads_as_none(
        self, goblins: object
    ) -> None:
        assert FinishReading({"stats": {"goblins": goblins}}).stat("goblins") is None

    def test_a_stat_the_finish_doesnt_have_reads_as_none(self) -> None:
        assert FinishReading({"stats": {"keys": 2}}).stat("goblins") is None
        assert FinishReading({"outcome": "won"}).stat("goblins") is None

    @pytest.mark.parametrize("stats", [None, 12, "goblins", ["goblins", 12]])
    def test_stats_that_arent_an_object_hold_no_stat(self, stats: object) -> None:
        assert FinishReading({"stats": stats}).stat("goblins") is None

    def test_a_stat_is_never_taken_from_outside_stats(self) -> None:
        assert FinishReading({"goblins": 12, "score": 40}).stat("goblins") is None
        assert FinishReading({"score": 40}).stat("score") is None

    @pytest.mark.parametrize("data", [None, "won", 7, ["outcome", "won"]])
    def test_data_that_isnt_an_object_reads_as_nothing(self, data: object) -> None:
        finish = FinishReading(data)

        assert finish.outcome is None
        assert finish.score is None
        assert finish.stat("goblins") is None
        assert not finish.was_won
