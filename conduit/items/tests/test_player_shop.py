from datetime import UTC, datetime

import pytest

from conduit.core.errors import ApiError
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.events.models import Event
from conduit.items.models import Gift, Purchase
from conduit.items.services import PlayerPoints, PlayerShop
from conduit.runs.models import Run
from conduit.users.models import User


@pytest.mark.django_db
class TestPlayerShop:
    @staticmethod
    def earned(session: Session, points: int) -> None:
        run = Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game="catch-the-answer",
            version="v1.1.0",
            started_at=datetime(2026, 12, 27, 18, 30, tzinfo=UTC),
        )
        for seq in range(1, points // 5 + 1):
            Event.objects.create(
                id=PrefixedId.generate(IdPrefix.EVENT),
                run=run,
                seq=seq,
                at=run.started_at,
                type="points",
                data={"points": 5},
            )

    def test_buying_spends_the_points_and_the_item_is_theirs(
        self, session: Session
    ) -> None:
        self.earned(session, 120)

        bought = PlayerShop(session.player).buy("head.wizard-hat", 100)

        assert (bought.item, bought.how, bought.cost) == (
            "head.wizard-hat",
            "bought",
            100,
        )
        assert PlayerPoints(session.player).left() == 20
        assert Purchase.objects.get().player == session.player

    def test_a_player_can_spend_every_last_point(self, session: Session) -> None:
        self.earned(session, 100)

        PlayerShop(session.player).buy("head.wizard-hat", 100)

        assert PlayerPoints(session.player).left() == 0

    def test_a_player_without_enough_points_is_told_how_many_they_have(
        self, session: Session
    ) -> None:
        self.earned(session, 40)

        with pytest.raises(ApiError) as refusal:
            PlayerShop(session.player).buy("head.wizard-hat", 100)

        assert refusal.value.status == 422
        assert refusal.value.message == "Comet has 40 points, and this costs 100"
        assert not Purchase.objects.exists()

    def test_buying_it_again_changes_nothing_and_costs_nothing(
        self, session: Session
    ) -> None:
        self.earned(session, 120)
        shop = PlayerShop(session.player)
        first = shop.buy("head.wizard-hat", 100)

        again = shop.buy("head.wizard-hat", 100)

        assert again == first
        assert Purchase.objects.count() == 1
        assert PlayerPoints(session.player).left() == 20

    def test_buying_what_they_already_won_or_were_given_costs_nothing(
        self, session: Session, admin_user: User
    ) -> None:
        self.earned(session, 120)
        Gift.objects.create(
            player=session.player,
            item="hand.laser-sword",
            note="For made beds",
            given_by=admin_user,
        )

        theirs = PlayerShop(session.player).buy("hand.laser-sword", 100)

        assert theirs.how == "given"
        assert not Purchase.objects.exists()
        assert PlayerPoints(session.player).left() == 120

    def test_having_it_already_matters_more_than_being_short_of_points(
        self, session: Session, admin_user: User
    ) -> None:
        Gift.objects.create(
            player=session.player,
            item="hand.laser-sword",
            note="For made beds",
            given_by=admin_user,
        )

        assert PlayerShop(session.player).buy("hand.laser-sword", 150).how == "given"

    @pytest.mark.parametrize("item", ["wizard hat", "Head.Wizard-Hat", "head."])
    def test_refuses_what_isnt_shaped_like_an_item(
        self, session: Session, item: str
    ) -> None:
        self.earned(session, 120)

        with pytest.raises(ApiError) as refusal:
            PlayerShop(session.player).buy(item, 100)

        assert refusal.value.status == 422
        assert refusal.value.message == PlayerShop.NOT_AN_ITEM

    def test_takes_an_item_the_lobby_has_never_listed(self, session: Session) -> None:
        self.earned(session, 50)

        assert PlayerShop(session.player).buy("tail.fox", 50).item == "tail.fox"
