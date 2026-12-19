import pytest

from conduit.core.times import TimeZoneName


class TestTimeZoneName:
    @pytest.mark.parametrize(
        "name", ["UTC", "America/New_York", "Europe/London", "Australia/Lord_Howe"]
    )
    def test_is_a_zone_the_world_actually_has(self, name: str) -> None:
        assert TimeZoneName.is_valid(name)

    @pytest.mark.parametrize(
        "name",
        [
            "",
            "New York",
            "america/new_york",
            "America",
            "EST5",
            "+02:00",
            "../../etc/passwd",
            None,
            -5,
        ],
    )
    def test_is_nothing_else(self, name: object) -> None:
        assert not TimeZoneName.is_valid(name)

    def test_starts_as_utc(self) -> None:
        assert TimeZoneName.DEFAULT == "UTC"
        assert TimeZoneName.is_valid(TimeZoneName.DEFAULT)
