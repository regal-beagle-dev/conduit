import pytest
from pydantic import ValidationError

from conduit.items.api.schemas import PurchaseSchemaInbound


class TestPurchaseSchemaInbound:
    @pytest.mark.parametrize("cost", [1, 100, 10_000])
    def test_takes_a_cost_from_1_to_10000(self, cost: int) -> None:
        assert PurchaseSchemaInbound(cost=cost).cost == cost

    @pytest.mark.parametrize("cost", [0, -5, 10_001, 2.5, "100", True, None, [100]])
    def test_refuses_anything_else_and_says_what_a_cost_is(self, cost: object) -> None:
        with pytest.raises(ValidationError) as refusal:
            PurchaseSchemaInbound(cost=cost)

        assert PurchaseSchemaInbound.NOT_A_COST in str(refusal.value)

    def test_needs_a_cost(self) -> None:
        with pytest.raises(ValidationError):
            PurchaseSchemaInbound()

    def test_ignores_a_field_the_contract_doesnt_list(self) -> None:
        assert PurchaseSchemaInbound(cost=100, item="head.crown").model_dump() == {
            "cost": 100
        }
