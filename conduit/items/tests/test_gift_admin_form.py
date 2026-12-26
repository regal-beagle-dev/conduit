import pytest

from conduit.items.forms import GiftAdminForm
from conduit.players.models import Player


@pytest.mark.django_db
class TestGiftAdminForm:
    @staticmethod
    def filled_in(to: Player, **changed: str) -> dict[str, str]:
        gift = {
            "player": to.id,
            "item": "hand.laser-sword",
            "note": "For a whole week of made beds",
        }
        return {**gift, **changed}

    def test_takes_a_player_an_item_and_a_note(self, player: Player) -> None:
        form = GiftAdminForm(self.filled_in(player))

        assert form.is_valid(), form.errors
        assert form.cleaned_data["item"] == "hand.laser-sword"

    def test_trims_the_space_around_an_item(self, player: Player) -> None:
        form = GiftAdminForm(self.filled_in(player, item="  head.crown "))

        assert form.is_valid(), form.errors
        assert form.cleaned_data["item"] == "head.crown"

    @pytest.mark.parametrize("item", ["laser sword", "Laser sword", "hand."])
    def test_refuses_what_isnt_shaped_like_an_item_and_says_what_one_looks_like(
        self, player: Player, item: str
    ) -> None:
        form = GiftAdminForm(self.filled_in(player, item=item))

        assert not form.is_valid()
        assert form.errors["item"] == [GiftAdminForm.NOT_AN_ITEM]

    def test_takes_an_item_the_lobby_has_never_listed(self, player: Player) -> None:
        assert GiftAdminForm(self.filled_in(player, item="tail.fox")).is_valid()

    @pytest.mark.parametrize("missing", ["player", "item", "note"])
    def test_needs_all_three(self, player: Player, missing: str) -> None:
        form = GiftAdminForm(self.filled_in(player, **{missing: ""}))

        assert not form.is_valid()
        assert missing in form.errors

    def test_offers_the_players_by_nickname(self, player: Player) -> None:
        Player.objects.create(group=player.group, nickname="Apollo")

        offered = [str(each) for each in GiftAdminForm().fields["player"].queryset]

        assert offered == ["Apollo", "Comet"]

    def test_points_the_item_at_the_list_the_page_fills_in(self) -> None:
        widget = GiftAdminForm().fields["item"].widget

        assert widget.attrs["list"] == GiftAdminForm.ITEMS_LIST
