import pytest

from conduit.events.services import AwardReading


class TestAwardReading:
    def test_reads_the_item_an_award_gives(self) -> None:
        assert AwardReading({"item": "head.party-hat"}).item == "head.party-hat"

    def test_ignores_whatever_else_the_event_carries(self) -> None:
        award = AwardReading({"item": "hand.oak-staff", "for": "Finishing the maze"})

        assert award.item == "hand.oak-staff"

    @pytest.mark.parametrize(
        "data",
        [
            {},
            {"item": None},
            {"item": "party-hat"},
            {"item": "Head.Party-Hat"},
            {"item": ["head.party-hat"]},
            {"item": "head." + "h" * 36},
        ],
    )
    def test_gives_no_item_when_it_is_missing_or_isnt_shaped_like_one(
        self, data: dict[str, object]
    ) -> None:
        assert AwardReading(data).item is None

    @pytest.mark.parametrize("data", [None, [], "head.party-hat", 7])
    def test_copes_with_an_event_that_carries_no_fields_at_all(
        self, data: object
    ) -> None:
        assert AwardReading(data).item is None
