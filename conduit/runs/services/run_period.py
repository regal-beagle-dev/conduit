from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import QuerySet

from conduit.core.errors import ApiError


class RunPeriod:
    BACKWARDS = "from must not be after to"

    def __init__(self, first_day: date | None, last_day: date | None) -> None:
        if first_day and last_day and first_day > last_day:
            raise ApiError(422, self.BACKWARDS)
        self.first_day = first_day
        self.last_day = last_day

    def starts_in(self, zone: ZoneInfo) -> datetime | None:
        if self.first_day is None:
            return None
        return self._midnight_starting(self.first_day, zone)

    def ends_in(self, zone: ZoneInfo) -> datetime | None:
        if self.last_day is None or self.last_day == date.max:
            return None
        return self._midnight_starting(self.last_day + timedelta(days=1), zone)

    def runs_started_in(self, runs: QuerySet, zone: ZoneInfo) -> QuerySet:
        starts, ends = self.starts_in(zone), self.ends_in(zone)
        if starts is not None:
            runs = runs.filter(started_at__gte=starts)
        if ends is not None:
            runs = runs.filter(started_at__lt=ends)
        return runs

    @staticmethod
    def _midnight_starting(day: date, zone: ZoneInfo) -> datetime:
        return datetime.combine(day, time.min, tzinfo=zone)
