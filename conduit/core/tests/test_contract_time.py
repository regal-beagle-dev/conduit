from datetime import UTC, datetime, timedelta, timezone

from conduit.core.times import ContractTime


class TestContractTime:
    def test_formats_a_time_the_way_the_contract_writes_one(self) -> None:
        moment = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)

        assert ContractTime.format(moment) == "2026-12-17T18:30:00Z"

    def test_leaves_out_fractions_of_a_second(self) -> None:
        moment = datetime(2026, 12, 17, 18, 30, 0, 987654, tzinfo=UTC)

        assert ContractTime.format(moment) == "2026-12-17T18:30:00Z"

    def test_converts_a_time_from_another_zone_to_utc(self) -> None:
        five_hours_behind = timezone(timedelta(hours=-5))
        moment = datetime(2026, 12, 17, 13, 30, 0, tzinfo=five_hours_behind)

        assert ContractTime.format(moment) == "2026-12-17T18:30:00Z"
