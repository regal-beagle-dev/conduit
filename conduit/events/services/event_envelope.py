from datetime import datetime
from functools import cached_property
from typing import Any

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.times import ContractTime


class EventEnvelope:
    NOT_AN_OBJECT = "an event must be a JSON object"
    BAD_ID = "id must be an event id"
    BAD_SEQ = "seq must be a whole number, 1 or more"
    BAD_AT = "at must be a time like " + ContractTime.EXAMPLE
    BAD_TYPE = "type must be text that isn't blank"
    HIGHEST_SEQ = 2_147_483_647

    def __init__(self, raw: Any) -> None:
        self.raw = raw

    @cached_property
    def problem(self) -> str | None:
        if not isinstance(self.raw, dict):
            return self.NOT_AN_OBJECT
        if not PrefixedId.is_valid(self.raw.get("id"), IdPrefix.EVENT):
            return self.BAD_ID
        if not self._is_a_seq(self.raw.get("seq")):
            return self.BAD_SEQ
        if self._moment is None:
            return self.BAD_AT
        kind = self.raw.get("type")
        if not isinstance(kind, str) or not kind.strip():
            return self.BAD_TYPE
        return None

    @property
    def id(self) -> str:
        return self.raw["id"]

    @property
    def seq(self) -> int:
        return self.raw["seq"]

    @property
    def at(self) -> datetime:
        return ContractTime.no_later_than_now(self._moment)

    @property
    def type(self) -> str:
        return self.raw["type"].strip()

    @cached_property
    def _moment(self) -> datetime | None:
        try:
            return ContractTime.parse(self.raw.get("at"))
        except ValueError:
            return None

    def _is_a_seq(self, seq: Any) -> bool:
        is_whole = isinstance(seq, int) and not isinstance(seq, bool)
        return is_whole and 1 <= seq <= self.HIGHEST_SEQ
