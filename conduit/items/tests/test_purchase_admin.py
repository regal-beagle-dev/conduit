from django.contrib.admin.utils import quote
from django.test import Client

from conduit.items.models import Purchase
from conduit.players.models import Player


class TestPurchaseAdmin:
    LIST = "/admin/items/purchase/"

    @staticmethod
    def page_of(purchase: Purchase) -> str:
        return f"/admin/items/purchase/{quote(purchase.id)}/change/"

    @staticmethod
    def bought(player: Player) -> Purchase:
        return Purchase.objects.create(player=player, item="head.wizard-hat", cost=100)

    def test_lists_what_each_player_bought_and_what_it_cost(
        self, signed_in: Client, player: Player
    ) -> None:
        self.bought(player)

        page = signed_in.get(self.LIST).content.decode()

        assert "Comet" in page
        assert "head.wizard-hat" in page
        assert "100" in page

    def test_a_purchases_page_shows_it(self, signed_in: Client, player: Player) -> None:
        purchase = self.bought(player)

        page = signed_in.get(self.page_of(purchase)).content.decode()

        assert purchase.id in page
        assert 'name="cost"' not in page

    def test_a_purchase_cant_be_added_changed_or_deleted(
        self, signed_in: Client, player: Player
    ) -> None:
        purchase = self.bought(player)
        changed = {"player": player.id, "item": "head.crown", "cost": 1}

        added = signed_in.post("/admin/items/purchase/add/", changed)
        edited = signed_in.post(self.page_of(purchase), changed)
        deleted = signed_in.post(
            f"/admin/items/purchase/{quote(purchase.id)}/delete/", {"post": "yes"}
        )

        assert (added.status_code, edited.status_code, deleted.status_code) == (
            403,
            403,
            403,
        )
        assert Purchase.objects.get().item == "head.wizard-hat"
