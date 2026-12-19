from datetime import UTC, date, datetime

from django.utils import timezone


class ContractTime:
    FORMAT = "%Y-%m-%dT%H:%M:%SZ"
    EXAMPLE = "2026-12-17T18:30:00Z"

    @classmethod
    def format(cls, moment: datetime) -> str:
        return moment.astimezone(UTC).strftime(cls.FORMAT)

    @classmethod
    def format_with_its_fraction(cls, moment: datetime) -> str:
        to_the_second = cls.format(moment)
        milliseconds = moment.microsecond // 1000
        if not milliseconds:
            return to_the_second
        return f"{to_the_second.removesuffix('Z')}.{milliseconds:03d}Z"

    @classmethod
    def parse(cls, text: object) -> datetime:
        if not isinstance(text, str) or cls._is_only_a_date(text):
            raise ValueError(f"not a time like {cls.EXAMPLE}")
        moment = datetime.fromisoformat(text)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        return moment.astimezone(UTC)

    @staticmethod
    def no_later_than_now(moment: datetime) -> datetime:
        return min(moment, timezone.now())

    @staticmethod
    def _is_only_a_date(text: str) -> bool:
        try:
            date.fromisoformat(text)
        except ValueError:
            return False
        return True
