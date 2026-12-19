import time
from datetime import UTC, datetime, timedelta, timezone

import pytest
from django.utils import timezone as django_timezone

from conduit.core.times import ContractTime


class TestContractTime:
    HALF_PAST_SIX = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)

    def test_formats_a_time_the_way_the_contract_writes_one(self) -> None:
        assert ContractTime.format(self.HALF_PAST_SIX) == "2026-12-17T18:30:00Z"

    def test_leaves_out_fractions_of_a_second_when_formatting(self) -> None:
        moment = self.HALF_PAST_SIX.replace(microsecond=987654)

        assert ContractTime.format(moment) == "2026-12-17T18:30:00Z"

    def test_converts_a_time_from_another_zone_to_utc_when_formatting(self) -> None:
        five_hours_behind = timezone(timedelta(hours=-5))
        moment = datetime(2026, 12, 17, 13, 30, 0, tzinfo=five_hours_behind)

        assert ContractTime.format(moment) == "2026-12-17T18:30:00Z"

    def test_can_write_a_time_back_with_the_fraction_a_device_sent(self) -> None:
        moment = self.HALF_PAST_SIX.replace(microsecond=250_999)

        assert ContractTime.format_with_its_fraction(moment) == (
            "2026-12-17T18:30:00.250Z"
        )

    def test_writes_a_whole_second_back_with_no_fraction(self) -> None:
        assert ContractTime.format_with_its_fraction(self.HALF_PAST_SIX) == (
            "2026-12-17T18:30:00Z"
        )

    def test_a_time_written_back_reads_as_the_same_moment(self) -> None:
        sent = "2026-12-17T18:30:00.007Z"

        assert ContractTime.format_with_its_fraction(ContractTime.parse(sent)) == sent

    @pytest.mark.parametrize(
        "text",
        [
            "2026-12-17T18:30:00Z",
            "2026-12-17T18:30:00.000Z",
            "2026-12-17T18:30:00+00:00",
            "2026-12-17T20:30:00+02:00",
            "2026-12-17T13:30:00-05:00",
            "2026-12-17 18:30:00Z",
            "20261217T183000Z",
            "2026-12-17T18:30Z",
        ],
    )
    def test_reads_every_iso_way_of_writing_the_same_moment(self, text: str) -> None:
        assert ContractTime.parse(text) == self.HALF_PAST_SIX

    def test_keeps_the_fraction_of_a_second_javascript_sends(self) -> None:
        parsed = ContractTime.parse("2026-12-17T18:30:00.250Z")

        assert parsed == self.HALF_PAST_SIX.replace(microsecond=250_000)

    def test_reads_a_time_with_no_zone_as_utc(self) -> None:
        assert ContractTime.parse("2026-12-17T18:30:00") == self.HALF_PAST_SIX

    def test_reads_a_time_with_no_zone_as_utc_whatever_zone_the_server_is_in(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with monkeypatch.context() as elsewhere:
            elsewhere.setenv("TZ", "America/New_York")
            time.tzset()
            parsed = ContractTime.parse("2026-12-17T18:30:00")
        time.tzset()

        assert parsed == self.HALF_PAST_SIX

    def test_always_answers_in_utc(self) -> None:
        assert ContractTime.parse("2026-12-17T20:30:00+02:00").tzinfo == UTC

    @pytest.mark.parametrize(
        "not_a_time",
        [
            "",
            "yesterday",
            "2026-12-17",
            "20261217",
            "18:30:00",
            "2026-13-45T00:00:00Z",
            " 2026-12-17T18:30:00Z",
            1797532200,
            1797532200.5,
            None,
            ["2026-12-17T18:30:00Z"],
        ],
    )
    def test_refuses_anything_that_isnt_an_iso_time(self, not_a_time: object) -> None:
        with pytest.raises(ValueError, match=r".+"):
            ContractTime.parse(not_a_time)

    def test_a_time_in_the_past_stands(self) -> None:
        assert ContractTime.no_later_than_now(self.HALF_PAST_SIX) == self.HALF_PAST_SIX

    def test_a_time_in_the_future_becomes_now(self) -> None:
        next_year = django_timezone.now() + timedelta(days=365)

        settled = ContractTime.no_later_than_now(next_year)

        assert abs(django_timezone.now() - settled) < timedelta(seconds=5)
