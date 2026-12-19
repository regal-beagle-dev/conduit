from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import QuerySet

from conduit.core.errors import ApiError


class ReportPeriod:
    BACKWARDS = "from must not be after to"

    def __init__(
        self, zone: ZoneInfo, first_day: date | None, last_day: date | None
    ) -> None:
        if first_day and last_day and first_day > last_day:
            raise ApiError(422, self.BACKWARDS)
        self.zone = zone
        self.first_day = first_day
        self.last_day = last_day

    @property
    def starts(self) -> datetime | None:
        return self._midnight_starting(self.first_day)

    @property
    def ends(self) -> datetime | None:
        if self.last_day is None or self.last_day == date.max:
            return None
        return self._midnight_starting(self.last_day + timedelta(days=1))

    def runs_started_in(self, runs: QuerySet) -> QuerySet:
        if self.starts is not None:
            runs = runs.filter(started_at__gte=self.starts)
        if self.ends is not None:
            runs = runs.filter(started_at__lt=self.ends)
        return runs

    def _midnight_starting(self, day: date | None) -> datetime | None:
        if day is None:
            return None
        return datetime.combine(day, time.min, tzinfo=self.zone)
