from datetime import UTC, datetime

from django.contrib.admin.utils import quote
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.players.services import PlayerRoster
from conduit.runs.models import Run


class TestPlayerAdmin:
    LIST = "/admin/players/player/"
    ADD = "/admin/players/player/add/"

    @staticmethod
    def change(player: Player) -> str:
        return f"/admin/players/player/{quote(player.id)}/change/"

    def test_lists_each_player_with_where_they_live(
        self, signed_in: Client, player: Player
    ) -> None:
        Player.objects.filter(pk=player.pk).update(time_zone="America/New_York")

        page = signed_in.get(self.LIST).content.decode()

        assert "Comet" in page
        assert "America/New_York" in page

    def test_shows_when_each_player_last_played(
        self, signed_in: Client, session: Session
    ) -> None:
        for day in (15, 17, 16):
            Run.objects.create(
                id=PrefixedId.generate(IdPrefix.RUN),
                session=session,
                game="tic-tac-toe",
                version="v1.0.1",
                started_at=datetime(2026, 12, day, 18, 30, tzinfo=UTC),
            )

        page = signed_in.get(self.LIST).content.decode()

        assert "17 Dec 2026, 18:30 UTC" in page
        assert "15 Dec 2026" not in page

    def test_a_player_who_never_played_is_still_listed(
        self, signed_in: Client, player: Player
    ) -> None:
        assert "Comet" in signed_in.get(self.LIST).content.decode()

    def test_an_admin_adds_a_player(self, signed_in: Client, group: Group) -> None:
        response = signed_in.post(
            self.ADD, {"nickname": "Vega", "time_zone": "Europe/London"}
        )

        assert response.status_code == 302
        vega = Player.objects.get()
        assert (vega.group, vega.nickname) == (group, "Vega")
        assert (vega.time_zone, vega.avatar) == ("Europe/London", {})

    def test_the_form_to_add_a_player_asks_only_for_what_an_admin_chooses(
        self, signed_in: Client, group: Group
    ) -> None:
        page = signed_in.get(self.ADD).content.decode()

        assert 'name="nickname"' in page
        assert 'name="time_zone"' in page
        assert "plr_" not in page

    def test_an_admin_renames_a_player_and_moves_their_time_zone(
        self, signed_in: Client, player: Player
    ) -> None:
        response = signed_in.post(
            self.change(player), {"nickname": "Comet 2", "time_zone": "Asia/Tokyo"}
        )

        assert response.status_code == 302
        player.refresh_from_db()
        assert (player.nickname, player.time_zone) == ("Comet 2", "Asia/Tokyo")

    def test_a_players_page_shows_their_id_but_wont_change_it(
        self, signed_in: Client, player: Player
    ) -> None:
        page = signed_in.get(self.change(player)).content.decode()
        signed_in.post(
            self.change(player),
            {"nickname": "Comet", "time_zone": "UTC", "id": "plr_" + "x" * 24},
        )

        assert player.id in page
        assert 'name="id"' not in page
        assert Player.objects.get().id == player.id

    def test_a_nickname_someone_else_has_is_refused_with_the_apis_sentence(
        self, signed_in: Client, player: Player
    ) -> None:
        response = signed_in.post(self.ADD, {"nickname": "comet", "time_zone": "UTC"})

        assert response.status_code == 200
        assert PlayerRoster.NICKNAME_TAKEN in response.content.decode()
        assert Player.objects.count() == 1

    def test_a_player_cant_be_deleted(self, signed_in: Client, player: Player) -> None:
        response = signed_in.post(
            f"/admin/players/player/{quote(player.id)}/delete/", {"post": "yes"}
        )

        assert response.status_code == 403
        assert Player.objects.filter(pk=player.pk).exists()

    def test_a_stranger_cant_see_the_players(
        self, client: Client, player: Player
    ) -> None:
        assert client.get(self.LIST).status_code == 302
