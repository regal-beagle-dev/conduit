from functools import cache
from zoneinfo import available_timezones


class TimeZoneName:
    DEFAULT = "UTC"
    MAX_LENGTH = 64
    EXAMPLE = "America/New_York"

    @classmethod
    def is_valid(cls, value: object) -> bool:
        return isinstance(value, str) and value in cls._known()

    @staticmethod
    @cache
    def _known() -> frozenset[str]:
        return frozenset(available_timezones())
