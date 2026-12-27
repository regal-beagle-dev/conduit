import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.items.models import Purchase
from conduit.players.models import Player


@pytest.mark.django_db
class TestPurchase:
    @pytest.fixture
    def purchase(self, player: Player) -> Purchase:
        return Purchase.objects.create(player=player, item="head.wizard-hat", cost=100)

    def test_gets_a_pur_id(self, purchase: Purchase) -> None:
        assert PrefixedId.is_valid(purchase.id, IdPrefix.PURCHASE)

    def test_is_called_by_its_item_and_what_it_cost(self, purchase: Purchase) -> None:
        assert str(purchase) == f"head.wizard-hat for 100 ({purchase.id})"

    def test_belongs_to_its_player(self, purchase: Purchase, player: Player) -> None:
        assert list(player.purchases.all()) == [purchase]

    def test_keeps_its_player_from_being_deleted(
        self, purchase: Purchase, player: Player
    ) -> None:
        with pytest.raises(ProtectedError):
            player.delete()

    def test_the_database_refuses_the_same_item_twice_for_one_player(
        self, purchase: Purchase, player: Player
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="bought_once"),
            transaction.atomic(),
        ):
            Purchase.objects.create(player=player, item=purchase.item, cost=50)

    def test_another_player_can_buy_the_same_item(self, purchase: Purchase) -> None:
        sibling = Player.objects.create(group=purchase.player.group, nickname="Vega")

        theirs = Purchase.objects.create(player=sibling, item=purchase.item, cost=100)

        assert theirs.item == purchase.item

    @pytest.mark.parametrize("cost", [0, 10_001])
    def test_the_database_refuses_a_cost_outside_1_to_10000(
        self, player: Player, cost: int
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="cost_is_1_to_10000"),
            transaction.atomic(),
        ):
            Purchase.objects.create(player=player, item="head.crown", cost=cost)

    def test_the_database_refuses_what_isnt_shaped_like_an_item(
        self, player: Player
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="item_is_an_item"),
            transaction.atomic(),
        ):
            Purchase.objects.create(player=player, item="wizard hat", cost=100)
