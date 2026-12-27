import pytest

from conduit.events.services import PointsReading


class TestPointsReading:
    @pytest.mark.parametrize("points", [1, 2, 5, 100])
    def test_reads_the_points_an_event_pays(self, points: int) -> None:
        assert PointsReading({"points": points}).points == points

    def test_ignores_whatever_else_the_event_carries(self) -> None:
        paid = PointsReading({"points": 2, "for": "Right first time"})

        assert paid.points == 2

    @pytest.mark.parametrize(
        "points", [0, -5, 101, 1000, 2.5, 2.0, "5", True, None, [5], {"points": 5}]
    )
    def test_counts_nothing_unless_it_is_a_whole_number_from_1_to_100(
        self, points: object
    ) -> None:
        assert PointsReading({"points": points}).points == 0

    @pytest.mark.parametrize("data", [None, [], "points", 7, {}])
    def test_copes_with_an_event_that_carries_no_points_at_all(
        self, data: object
    ) -> None:
        assert PointsReading(data).points == 0
