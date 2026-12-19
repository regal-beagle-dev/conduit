from abc import ABC, abstractmethod
from datetime import datetime

from conduit.events.services import FinishReading
from conduit.players.models import Player


class Standing(ABC):
    def __init__(self, player: Player) -> None:
        self.player = player
        self.value: int | None = None
        self.at: datetime | None = None

    @property
    def is_placed(self) -> bool:
        return self.value is not None

    @abstractmethod
    def count(self, finish: FinishReading, at: datetime) -> None: ...
