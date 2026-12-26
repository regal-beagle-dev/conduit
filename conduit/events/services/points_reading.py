from typing import Any


class PointsReading:
    MOST = 100

    def __init__(self, data: Any) -> None:
        self.data = data if isinstance(data, dict) else {}

    @property
    def points(self) -> int:
        points = self.data.get("points")
        is_whole = isinstance(points, int) and not isinstance(points, bool)
        return points if is_whole and 1 <= points <= self.MOST else 0
