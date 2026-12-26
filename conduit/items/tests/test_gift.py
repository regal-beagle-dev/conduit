import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.items.models import Gift
from conduit.players.models import Player
from conduit.users.models import User


@pytest.mark.django_db
class TestGift:
    @pytest.fixture
    def gift(self, player: Player, admin_user: User) -> Gift:
        return Gift.objects.create(
            player=player,
            item="hand.laser-sword",
            note="For a whole week of made beds",
            given_by=admin_user,
        )

    def test_gets_a_gft_id(self, gift: Gift) -> None:
        assert PrefixedId.is_valid(gift.id, IdPrefix.GIFT)

    def test_is_called_by_its_item(self, gift: Gift) -> None:
        assert str(gift) == f"hand.laser-sword ({gift.id})"

    def test_remembers_who_gave_it_and_what_for(
        self, gift: Gift, admin_user: User
    ) -> None:
        assert gift.given_by == admin_user
        assert gift.note == "For a whole week of made beds"

    def test_belongs_to_its_player(self, gift: Gift, player: Player) -> None:
        assert list(player.gifts.all()) == [gift]

    def test_keeps_its_player_and_its_giver_from_being_deleted(
        self, gift: Gift, player: Player, admin_user: User
    ) -> None:
        with pytest.raises(ProtectedError):
            player.delete()
        with pytest.raises(ProtectedError):
            admin_user.delete()

    @pytest.mark.parametrize("item", ["laser-sword", "Hand.Laser-Sword", ""])
    def test_the_database_refuses_what_isnt_shaped_like_an_item(
        self, player: Player, admin_user: User, item: str
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="item_is_an_item"),
            transaction.atomic(),
        ):
            Gift.objects.create(
                player=player, item=item, note="A mistake", given_by=admin_user
            )

    def test_the_database_refuses_an_id_of_another_kind(
        self, player: Player, admin_user: User
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="id_is_gft"),
            transaction.atomic(),
        ):
            Gift.objects.create(
                id=PrefixedId.generate(IdPrefix.PLAYER),
                player=player,
                item="hand.laser-sword",
                note="A mistake",
                given_by=admin_user,
            )
