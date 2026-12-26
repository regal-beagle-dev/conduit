from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.items.models import Gift, Purchase
from conduit.items.services import HeldItem, PlayerItems
from conduit.players.models import Player
from conduit.runs.models import Run
from conduit.users.models import User


@pytest.mark.django_db
class TestPlayerItems:
    HALF_SIX = datetime(2026, 12, 27, 18, 30, 0, tzinfo=UTC)

    @classmethod
    def played(cls, session: Session, game: str = "tic-tac-toe") -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.1.0",
            started_at=cls.HALF_SIX,
        )

    @staticmethod
    def happened(run: Run, seq: int, kind: str, minutes: int, **data: Any) -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=run.started_at + timedelta(minutes=minutes),
            type=kind,
            data=data,
        )

    @staticmethod
    def given(player: Player, admin: User, item: str, at: datetime) -> Gift:
        gift = Gift.objects.create(
            player=player, item=item, note=f"For {item}", given_by=admin
        )
        Gift.objects.filter(pk=gift.pk).update(created_at=at)
        return gift

    def test_a_player_who_has_won_nothing_has_nothing(self, player: Player) -> None:
        assert PlayerItems(player).held() == []

    def test_an_award_gives_the_player_its_item_with_the_game_it_was_won_in(
        self, session: Session
    ) -> None:
        run = self.played(session, "catch-the-answer")
        self.happened(run, 1, "award", 2, item="head.party-hat")

        assert PlayerItems(session.player).held() == [
            HeldItem(
                item="head.party-hat",
                at=self.HALF_SIX + timedelta(minutes=2),
                how="won",
                game="catch-the-answer",
            )
        ]

    def test_a_gift_gives_the_player_its_item_with_the_note(
        self, player: Player, admin_user: User
    ) -> None:
        self.given(player, admin_user, "hand.laser-sword", self.HALF_SIX)

        assert PlayerItems(player).held() == [
            HeldItem(
                item="hand.laser-sword",
                at=self.HALF_SIX,
                how="given",
                note="For hand.laser-sword",
            )
        ]

    def test_lists_what_a_player_has_oldest_first_whichever_way_it_came(
        self, session: Session, admin_user: User
    ) -> None:
        run = self.played(session)
        self.happened(run, 1, "award", 30, item="head.crown")
        self.given(session.player, admin_user, "hand.balloon", self.HALF_SIX)
        self.happened(run, 2, "award", 10, item="head.party-hat")

        held = PlayerItems(session.player).held()

        assert [each.item for each in held] == [
            "hand.balloon",
            "head.party-hat",
            "head.crown",
        ]

    def test_an_item_is_listed_once_from_the_first_time_they_got_it(
        self, session: Session, admin_user: User
    ) -> None:
        run = self.played(session, "keepy-uppy")
        self.happened(run, 1, "award", 10, item="head.party-hat")
        self.happened(run, 2, "award", 20, item="head.party-hat")
        after = self.HALF_SIX + timedelta(hours=1)
        self.given(session.player, admin_user, "head.party-hat", after)

        held = PlayerItems(session.player).held()

        assert len(held) == 1
        assert (held[0].how, held[0].game) == ("won", "keepy-uppy")
        assert held[0].at == self.HALF_SIX + timedelta(minutes=10)

    def test_a_gift_made_before_the_award_is_the_one_listed(
        self, session: Session, admin_user: User
    ) -> None:
        before = self.HALF_SIX - timedelta(days=1)
        self.given(session.player, admin_user, "head.party-hat", before)
        self.happened(self.played(session), 1, "award", 10, item="head.party-hat")

        held = PlayerItems(session.player).held()

        assert [(each.how, each.at) for each in held] == [("given", before)]

    def test_an_award_counts_whatever_becomes_of_its_run(
        self, session: Session
    ) -> None:
        abandoned = self.played(session)
        self.happened(abandoned, 1, "award", 1, item="head.party-hat")
        with_a_gap = self.played(session)
        self.happened(with_a_gap, 3, "award", 2, item="head.crown")

        held = PlayerItems(session.player).held()

        assert [each.item for each in held] == ["head.party-hat", "head.crown"]

    @pytest.mark.parametrize(
        "data", [{}, {"item": "party-hat"}, {"item": None}, {"item": 7}]
    )
    def test_an_award_with_no_item_or_a_misshapen_one_gives_nothing(
        self, session: Session, data: dict[str, object]
    ) -> None:
        self.happened(self.played(session), 1, "award", 1, **data)

        assert PlayerItems(session.player).held() == []
        assert Event.objects.count() == 1

    def test_only_award_events_give_items(self, session: Session) -> None:
        run = self.played(session)
        self.happened(run, 1, "finish", 1, item="head.party-hat", outcome="won")
        self.happened(run, 2, "prize", 2, item="head.crown")

        assert PlayerItems(session.player).held() == []

    def test_lists_only_what_this_player_has(
        self, session: Session, device: Device, admin_user: User
    ) -> None:
        sibling = Player.objects.create(group=session.player.group, nickname="Vega")
        theirs = Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=device,
            player=sibling,
            started_at=self.HALF_SIX,
        )
        self.happened(self.played(theirs), 1, "award", 1, item="head.crown")
        self.given(sibling, admin_user, "hand.balloon", self.HALF_SIX)

        assert PlayerItems(session.player).held() == []
        assert len(PlayerItems(sibling).held()) == 2

    def test_an_item_the_lobby_has_never_listed_is_still_theirs(
        self, session: Session
    ) -> None:
        self.happened(self.played(session), 1, "award", 1, item="tail.fox")

        assert [each.item for each in PlayerItems(session.player).held()] == [
            "tail.fox"
        ]

    def test_a_purchase_gives_the_player_its_item_with_what_it_cost(
        self, player: Player
    ) -> None:
        purchase = Purchase.objects.create(
            player=player, item="head.wizard-hat", cost=100
        )

        assert PlayerItems(player).held() == [
            HeldItem(
                item="head.wizard-hat", at=purchase.created_at, how="bought", cost=100
            )
        ]

    def test_says_whether_a_player_has_one_item_and_how_they_got_it(
        self, player: Player, admin_user: User
    ) -> None:
        self.given(player, admin_user, "hand.balloon", self.HALF_SIX)
        items = PlayerItems(player)

        assert items.holding("hand.balloon").how == "given"
        assert items.holding("head.crown") is None
