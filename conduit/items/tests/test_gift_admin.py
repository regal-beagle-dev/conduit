from django.contrib.admin.utils import quote
from django.test import Client

from conduit.items.forms import GiftAdminForm
from conduit.items.models import Gift
from conduit.items.services import PlayerItems
from conduit.players.models import Player
from conduit.users.models import User


class TestGiftAdmin:
    LIST = "/admin/items/gift/"
    ADD = "/admin/items/gift/add/"
    A_GIFT = {"item": "hand.laser-sword", "note": "For a whole week of made beds"}

    @staticmethod
    def page_of(gift: Gift) -> str:
        return f"/admin/items/gift/{quote(gift.id)}/change/"

    @classmethod
    def given(cls, player: Player, admin: User) -> Gift:
        return Gift.objects.create(player=player, given_by=admin, **cls.A_GIFT)

    def test_an_admin_gives_a_player_an_item(
        self, signed_in: Client, player: Player, admin_user: User
    ) -> None:
        response = signed_in.post(self.ADD, {"player": player.id, **self.A_GIFT})

        assert response.status_code == 302
        gift = Gift.objects.get()
        assert (gift.player, gift.item) == (player, "hand.laser-sword")
        assert gift.note == "For a whole week of made beds"
        assert gift.given_by == admin_user

    def test_what_was_given_is_the_players_from_then_on(
        self, signed_in: Client, player: Player
    ) -> None:
        signed_in.post(self.ADD, {"player": player.id, **self.A_GIFT})

        held = PlayerItems(player).held()

        assert [(each.item, each.how) for each in held] == [
            ("hand.laser-sword", "given")
        ]

    def test_the_form_asks_for_a_player_an_item_and_a_note_and_nothing_else(
        self, signed_in: Client, player: Player
    ) -> None:
        page = signed_in.get(self.ADD).content.decode()

        assert 'name="player"' in page
        assert 'name="item"' in page
        assert 'name="note"' in page
        assert 'name="given_by"' not in page
        assert "gft_" not in page

    def test_the_form_loads_the_script_that_offers_the_arcades_items(
        self, signed_in: Client, player: Player
    ) -> None:
        page = signed_in.get(self.ADD).content.decode()

        assert 'src="/static/js/gift-items.js"' in page
        assert f'list="{GiftAdminForm.ITEMS_LIST}"' in page

    def test_an_item_that_isnt_shaped_like_one_is_refused_with_a_sentence(
        self, signed_in: Client, player: Player
    ) -> None:
        response = signed_in.post(
            self.ADD, {"player": player.id, "item": "laser sword", "note": "Oops"}
        )

        assert response.status_code == 200
        assert "an item&#x27;s id" in response.content.decode()
        assert not Gift.objects.exists()

    def test_lists_each_gift_with_who_it_went_to_and_what_for(
        self, signed_in: Client, player: Player, admin_user: User
    ) -> None:
        self.given(player, admin_user)

        page = signed_in.get(self.LIST).content.decode()

        assert "Comet" in page
        assert "hand.laser-sword" in page
        assert "For a whole week of made beds" in page
        assert "first-admin" in page

    def test_a_gifts_page_shows_it_and_who_gave_it(
        self, signed_in: Client, player: Player, admin_user: User
    ) -> None:
        gift = self.given(player, admin_user)

        page = signed_in.get(self.page_of(gift)).content.decode()

        assert gift.id in page
        assert "first-admin" in page
        assert 'name="item"' not in page

    def test_a_gift_cant_be_changed_once_it_is_given(
        self, signed_in: Client, player: Player, admin_user: User
    ) -> None:
        gift = self.given(player, admin_user)

        response = signed_in.post(
            self.page_of(gift), {"player": player.id, "item": "head.crown", "note": "-"}
        )

        assert response.status_code == 403
        gift.refresh_from_db()
        assert gift.item == "hand.laser-sword"

    def test_a_gift_cant_be_taken_back(
        self, signed_in: Client, player: Player, admin_user: User
    ) -> None:
        gift = self.given(player, admin_user)

        response = signed_in.post(
            f"/admin/items/gift/{quote(gift.id)}/delete/", {"post": "yes"}
        )

        assert response.status_code == 403
        assert Gift.objects.filter(pk=gift.pk).exists()

    def test_the_page_is_for_admins_only(self, client: Client, player: Player) -> None:
        response = client.get(self.ADD)

        assert response.status_code == 302
        assert response["Location"].startswith("/admin/login/")
