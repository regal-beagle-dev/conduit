import pytest

from conduit.core.ids import IdPrefix


class TestIdPrefix:
    def test_lists_exactly_the_contracts_prefixes(self) -> None:
        assert {prefix.value for prefix in IdPrefix} == {
            "grp",
            "usr",
            "plr",
            "dev",
            "ses",
            "run",
            "evt",
            "sav",
            "gft",
            "pur",
            "set",
            "wpn",
            "rom",
        }

    def test_refuses_a_prefix_the_contract_doesnt_have(self) -> None:
        with pytest.raises(ValueError, match="xyz"):
            IdPrefix("xyz")
