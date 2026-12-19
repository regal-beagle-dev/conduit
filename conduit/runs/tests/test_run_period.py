from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from conduit.core.errors import ApiError
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.runs.models import Run
from conduit.runs.services import RunPeriod


@pytest.mark.django_db
class TestRunPeriod:
    NEW_YORK = ZoneInfo("America/New_York")
    TOKYO = ZoneInfo("Asia/Tokyo")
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

    @staticmethod
    def at(utc: str) -> datetime:
        return datetime.fromisoformat(utc).replace(tzinfo=UTC)

    def test_starts_at_midnight_on_the_first_day_in_the_zone_asked_about(self) -> None:
        period = RunPeriod(self.THE_17TH, None)

        assert period.starts_in(self.NEW_YORK) == self.at("2026-12-17T05:00:00")
        assert period.starts_in(self.TOKYO) == self.at("2026-12-16T15:00:00")

    def test_ends_at_midnight_after_the_last_day_in_the_zone_asked_about(self) -> None:
        period = RunPeriod(None, self.THE_17TH)

        assert period.ends_in(self.NEW_YORK) == self.at("2026-12-18T05:00:00")
        assert period.ends_in(self.TOKYO) == self.at("2026-12-17T15:00:00")

    def test_a_day_the_clocks_go_forward_is_an_hour_short(self) -> None:
        clocks_change = date(2026, 3, 8)

        period = RunPeriod(clocks_change, clocks_change)

        starts = period.starts_in(self.NEW_YORK).astimezone(UTC)
        assert period.ends_in(self.NEW_YORK).astimezone(UTC) - starts == timedelta(
            hours=23
        )

    def test_with_no_dates_it_has_no_start_and_no_end(self) -> None:
        period = RunPeriod(None, None)

        assert period.starts_in(self.NEW_YORK) is None
        assert period.ends_in(self.NEW_YORK) is None

    def test_one_day_can_be_both_the_first_and_the_last(self) -> None:
        period = RunPeriod(self.THE_17TH, self.THE_17TH)

        assert period.ends_in(UTC) - period.starts_in(UTC) == timedelta(days=1)

    def test_a_first_day_after_the_last_is_refused(self) -> None:
        with pytest.raises(ApiError) as refusal:
            RunPeriod(date(2026, 12, 18), self.THE_17TH)

        assert refusal.value.status == 422
        assert refusal.value.message == RunPeriod.BACKWARDS

    def test_the_last_day_there_can_be_has_no_end(self) -> None:
        assert RunPeriod(None, date.max).ends_in(UTC) is None

    def test_keeps_the_runs_that_started_on_its_days(self, session: Session) -> None:
        the_night_before = self.run_started(session, self.at("2026-12-17T04:59:59"))
        at_midnight = self.run_started(session, self.at("2026-12-17T05:00:00"))
        last_thing = self.run_started(session, self.at("2026-12-18T04:59:59"))
        the_morning_after = self.run_started(session, self.at("2026-12-18T05:00:00"))
        period = RunPeriod(self.THE_17TH, self.THE_17TH)

        kept = set(period.runs_started_in(Run.objects.all(), self.NEW_YORK))

        assert kept == {at_midnight, last_thing}
        assert the_night_before not in kept
        assert the_morning_after not in kept

    def test_the_same_days_keep_different_runs_in_another_zone(
        self, session: Session
    ) -> None:
        early_in_tokyo = self.run_started(session, self.at("2026-12-16T15:00:00"))
        early_in_new_york = self.run_started(session, self.at("2026-12-17T16:00:00"))
        period = RunPeriod(self.THE_17TH, self.THE_17TH)

        in_tokyo = set(period.runs_started_in(Run.objects.all(), self.TOKYO))
        in_new_york = set(period.runs_started_in(Run.objects.all(), self.NEW_YORK))

        assert in_tokyo == {early_in_tokyo}
        assert in_new_york == {early_in_new_york}

    def test_with_only_a_first_day_it_keeps_everything_from_then_on(
        self, session: Session
    ) -> None:
        before = self.run_started(session, self.at("2026-12-16T00:00:00"))
        after = self.run_started(session, self.at("2027-06-01T00:00:00"))

        kept = RunPeriod(self.THE_17TH, None).runs_started_in(Run.objects.all(), UTC)

        assert list(kept) == [after]
        assert before not in kept

    def test_with_only_a_last_day_it_keeps_everything_up_to_then(
        self, session: Session
    ) -> None:
        before = self.run_started(session, self.at("2020-01-01T00:00:00"))
        self.run_started(session, self.at("2026-12-18T00:00:00"))

        kept = RunPeriod(None, self.THE_17TH).runs_started_in(Run.objects.all(), UTC)

        assert list(kept) == [before]

    def test_with_no_dates_it_keeps_every_run(self, session: Session) -> None:
        self.run_started(session, self.at("2020-01-01T00:00:00"))
        self.run_started(session, self.at("2027-06-01T00:00:00"))

        kept = RunPeriod(None, None).runs_started_in(Run.objects.all(), UTC)

        assert kept.count() == 2

    @pytest.mark.parametrize("zone", ["Pacific/Kiritimati", "Pacific/Pago_Pago"])
    def test_the_far_ends_of_the_calendar_can_be_asked_for(
        self, session: Session, zone: str
    ) -> None:
        run = self.run_started(session, self.at("2026-12-17T00:00:00"))

        period = RunPeriod(date.min, date.max)

        assert list(period.runs_started_in(Run.objects.all(), ZoneInfo(zone))) == [run]
