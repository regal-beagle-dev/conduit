from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from conduit.core.errors import ApiError
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.reports.services import ReportPeriod
from conduit.runs.models import Run


@pytest.mark.django_db
class TestReportPeriod:
    NEW_YORK = ZoneInfo("America/New_York")
    THE_17TH = date(2026, 12, 17)

    @staticmethod
    def run_started(session: Session, at: datetime) -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game="tic-tac-toe",
            version="v1.0.1",
            started_at=at,
        )

    def test_starts_at_midnight_on_the_first_day_where_the_player_lives(self) -> None:
        period = ReportPeriod(self.NEW_YORK, self.THE_17TH, None)

        assert period.starts == datetime(2026, 12, 17, 5, 0, 0, tzinfo=UTC)

    def test_ends_at_midnight_after_the_last_day_where_the_player_lives(self) -> None:
        period = ReportPeriod(self.NEW_YORK, None, self.THE_17TH)

        assert period.ends == datetime(2026, 12, 18, 5, 0, 0, tzinfo=UTC)

    def test_a_day_the_clocks_go_forward_is_an_hour_short(self) -> None:
        clocks_change = date(2026, 3, 8)

        period = ReportPeriod(self.NEW_YORK, clocks_change, clocks_change)

        length = period.ends.astimezone(UTC) - period.starts.astimezone(UTC)
        assert length == timedelta(hours=23)

    def test_with_no_dates_it_has_no_start_and_no_end(self) -> None:
        period = ReportPeriod(self.NEW_YORK, None, None)

        assert (period.starts, period.ends) == (None, None)

    def test_one_day_can_be_both_the_first_and_the_last(self) -> None:
        period = ReportPeriod(UTC, self.THE_17TH, self.THE_17TH)

        assert period.ends - period.starts == timedelta(days=1)

    def test_a_first_day_after_the_last_is_refused(self) -> None:
        with pytest.raises(ApiError) as refusal:
            ReportPeriod(UTC, date(2026, 12, 18), self.THE_17TH)

        assert refusal.value.status == 422
        assert refusal.value.message == ReportPeriod.BACKWARDS

    def test_the_last_day_there_can_be_has_no_end(self) -> None:
        assert ReportPeriod(UTC, None, date.max).ends is None

    def test_keeps_the_runs_that_started_on_its_days(self, session: Session) -> None:
        the_night_before = self.run_started(
            session, datetime(2026, 12, 17, 4, 59, 59, tzinfo=UTC)
        )
        at_midnight = self.run_started(
            session, datetime(2026, 12, 17, 5, 0, 0, tzinfo=UTC)
        )
        last_thing = self.run_started(
            session, datetime(2026, 12, 18, 4, 59, 59, tzinfo=UTC)
        )
        the_morning_after = self.run_started(
            session, datetime(2026, 12, 18, 5, 0, 0, tzinfo=UTC)
        )
        period = ReportPeriod(self.NEW_YORK, self.THE_17TH, self.THE_17TH)

        kept = set(period.runs_started_in(Run.objects.all()))

        assert kept == {at_midnight, last_thing}
        assert the_night_before not in kept
        assert the_morning_after not in kept

    def test_with_only_a_first_day_it_keeps_everything_from_then_on(
        self, session: Session
    ) -> None:
        before = self.run_started(session, datetime(2026, 12, 16, tzinfo=UTC))
        after = self.run_started(session, datetime(2027, 6, 1, tzinfo=UTC))

        period = ReportPeriod(UTC, self.THE_17TH, None)

        assert list(period.runs_started_in(Run.objects.all())) == [after]
        assert before not in period.runs_started_in(Run.objects.all())

    def test_with_only_a_last_day_it_keeps_everything_up_to_then(
        self, session: Session
    ) -> None:
        before = self.run_started(session, datetime(2020, 1, 1, tzinfo=UTC))
        self.run_started(session, datetime(2026, 12, 18, tzinfo=UTC))

        period = ReportPeriod(UTC, None, self.THE_17TH)

        assert list(period.runs_started_in(Run.objects.all())) == [before]

    def test_with_no_dates_it_keeps_every_run(self, session: Session) -> None:
        self.run_started(session, datetime(2020, 1, 1, tzinfo=UTC))
        self.run_started(session, datetime(2027, 6, 1, tzinfo=UTC))

        period = ReportPeriod(UTC, None, None)

        assert period.runs_started_in(Run.objects.all()).count() == 2

    @pytest.mark.parametrize("zone", ["Pacific/Kiritimati", "Pacific/Pago_Pago"])
    def test_the_far_ends_of_the_calendar_can_be_asked_for(
        self, session: Session, zone: str
    ) -> None:
        run = self.run_started(session, datetime(2026, 12, 17, tzinfo=UTC))

        period = ReportPeriod(ZoneInfo(zone), date.min, date.max)

        assert list(period.runs_started_in(Run.objects.all())) == [run]
