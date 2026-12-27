from collections.abc import Iterator

import pytest

from conduit.core.points import PlayerPointsSource


class TestPlayerPointsSource:
    @pytest.fixture(autouse=True)
    def put_back(self) -> Iterator[None]:
        used = PlayerPointsSource._left_for
        yield
        PlayerPointsSource._left_for = used

    def test_answers_with_whatever_it_was_told_to_use(self) -> None:
        PlayerPointsSource.use(lambda player: len(player))

        assert PlayerPointsSource.left_for("Comet") == 5

    def test_says_nobody_has_points_until_something_says_otherwise(self) -> None:
        PlayerPointsSource._left_for = None

        assert PlayerPointsSource.left_for("Comet") == 0

    def test_is_told_by_the_items_app_when_conduit_starts(self) -> None:
        assert PlayerPointsSource._left_for is not None
