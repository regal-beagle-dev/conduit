from dataclasses import dataclass
from http.cookies import Morsel
from typing import Any


@dataclass(frozen=True)
class ArcadeResponse:
    status: int
    body: Any
    cookie: Morsel | None
