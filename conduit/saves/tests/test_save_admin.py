from datetime import UTC, datetime, timedelta
from typing import Any

from django.contrib.admin.utils import quote
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.players.models import Player
from conduit.saves.models import Save


class TestSaveAdmin:
    LIST = "/admin/saves/save/"
    TEN_TO_SEVEN = datetime(2026, 12, 17, 18, 40, 0, tzinfo=UTC)
    CURRENT = '<span class="arcade-pill arcade-pill--complete">Current</span>'

    @classmethod
    def saved(
        cls, session: Session, hours_ago: int = 0, data: Any = None, **fields: Any
    ) -> Save:
        return Save.objects.create(
            **{
                "id": PrefixedId.generate(IdPrefix.SAVE),
                "player": session.player,
                "game": "tic-tac-toe",
                "session": session,
                "saved_at": cls.TEN_TO_SEVEN - timedelta(hours=hours_ago),
                "data": data,
                **fields,
            }
        )

    @staticmethod
    def page_for(save: Save) -> str:
        return f"/admin/saves/save/{quote(save.id)}/change/"

    def test_lists_every_version_with_whose_it_is_and_when(
        self, signed_in: Client, session: Session
    ) -> None:
        self.saved(session, hours_ago=0)
        self.saved(session, hours_ago=5)

        page = signed_in.get(self.LIST).content.decode()

        assert "2 saves" in page
        assert "Comet" in page
        assert "17 Dec 2026, 18:40 UTC" in page
        assert "17 Dec 2026, 13:40 UTC" in page

    def test_marks_only_the_newest_version_as_current(
        self, signed_in: Client, session: Session
    ) -> None:
        newest = self.saved(session, hours_ago=0)
        older = self.saved(session, hours_ago=5)

        listed = signed_in.get(self.LIST).content.decode()

        assert listed.count(self.CURRENT) == 1
        assert self.CURRENT in signed_in.get(self.page_for(newest)).content.decode()
        assert self.CURRENT not in signed_in.get(self.page_for(older)).content.decode()

    def test_each_player_and_game_has_a_current_save_of_its_own(
        self, signed_in: Client, session: Session
    ) -> None:
        sibling = Player.objects.create(group=session.player.group, nickname="Vega")
        self.saved(session, hours_ago=0)
        self.saved(session, hours_ago=9, game="escape-moria")
        self.saved(session, hours_ago=3, player=sibling)

        assert signed_in.get(self.LIST).content.decode().count(self.CURRENT) == 3

    def test_of_two_saved_at_the_same_moment_the_one_that_arrived_last_is_current(
        self, signed_in: Client, session: Session
    ) -> None:
        arrived_last = self.saved(session)
        arrived_first = self.saved(session)
        Save.objects.filter(pk=arrived_last.pk).update(
            created_at=arrived_first.created_at + timedelta(hours=1)
        )

        assert self.CURRENT in (
            signed_in.get(self.page_for(arrived_last)).content.decode()
        )
        assert self.CURRENT not in (
            signed_in.get(self.page_for(arrived_first)).content.decode()
        )

    def test_a_saves_page_shows_what_the_game_saved(
        self, signed_in: Client, session: Session
    ) -> None:
        save = self.saved(session, data={"chapter": "bridge"})

        page = signed_in.get(self.page_for(save)).content.decode()

        assert "&quot;chapter&quot;: &quot;bridge&quot;" in page
        assert save.id in page

    def test_can_be_narrowed_to_one_game(
        self, signed_in: Client, session: Session
    ) -> None:
        self.saved(session)
        moria = self.saved(session, game="escape-moria")

        narrowed = signed_in.get(f"{self.LIST}?game__exact=escape-moria")

        assert list(narrowed.context["cl"].result_list) == [moria]

    def test_a_save_can_only_be_read(self, signed_in: Client, session: Session) -> None:
        save = self.saved(session, data={"chapter": "bridge"})

        assert signed_in.get(f"{self.LIST}add/").status_code == 403
        assert (
            signed_in.post(self.page_for(save), {"game": "another-game"}).status_code
            == 403
        )
        assert (
            signed_in.post(
                f"/admin/saves/save/{quote(save.id)}/delete/", {"post": "yes"}
            ).status_code
            == 403
        )
        save.refresh_from_db()
        assert (save.game, save.data) == ("tic-tac-toe", {"chapter": "bridge"})

    def test_offers_no_way_to_put_an_older_save_back_yet(
        self, signed_in: Client, session: Session
    ) -> None:
        older = self.saved(session, hours_ago=5)
        self.saved(session)

        page = signed_in.get(self.page_for(older)).content.decode()

        assert "Put back" not in page
