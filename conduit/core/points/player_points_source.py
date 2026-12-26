from collections.abc import Callable
from typing import Any


class PlayerPointsSource:
    _left_for: Callable[[Any], int] | None = None

    @classmethod
    def use(cls, left_for: Callable[[Any], int]) -> None:
        cls._left_for = left_for

    @classmethod
    def left_for(cls, player: Any) -> int:
        return cls._left_for(player) if cls._left_for else 0
