import pytest

from conduit.groups.models import Group
from conduit.players.forms import PlayerAdminForm
from conduit.players.models import Player
from conduit.players.services import PlayerRoster


@pytest.mark.django_db
class TestPlayerAdminForm:
    @staticmethod
    def filled_in(nickname: str = "Vega", time_zone: str = "UTC") -> dict[str, str]:
        return {"nickname": nickname, "time_zone": time_zone}

    def test_adds_a_player_to_the_group(self, group: Group) -> None:
        form = PlayerAdminForm(self.filled_in("Vega", "America/New_York"))

        assert form.is_valid(), form.errors
        player = form.save()

        assert (player.group, player.nickname) == (group, "Vega")
        assert (player.time_zone, player.avatar) == ("America/New_York", {})

    def test_makes_the_group_when_the_first_player_is_added_before_any_device(
        self, db: None
    ) -> None:
        form = PlayerAdminForm(self.filled_in())

        assert form.is_valid(), form.errors
        player = form.save()

        assert Group.objects.get() == player.group

    def test_offers_utc_until_a_time_zone_is_picked(self) -> None:
        assert PlayerAdminForm().fields["time_zone"].initial == "UTC"

    def test_offers_every_time_zone_by_name(self) -> None:
        offered = [name for name, _ in PlayerAdminForm().fields["time_zone"].choices]

        assert "America/New_York" in offered
        assert "Europe/London" in offered

    def test_refuses_a_time_zone_the_world_doesnt_have(self, group: Group) -> None:
        form = PlayerAdminForm(self.filled_in(time_zone="Mars/Olympus_Mons"))

        assert not form.is_valid()
        assert "time_zone" in form.errors

    def test_trims_the_space_around_a_nickname(self, group: Group) -> None:
        form = PlayerAdminForm(self.filled_in("  Vega  "))

        assert form.is_valid(), form.errors
        assert form.save().nickname == "Vega"

    @pytest.mark.parametrize("nickname", ["", "   "])
    def test_refuses_a_blank_nickname(self, group: Group, nickname: str) -> None:
        form = PlayerAdminForm(self.filled_in(nickname))

        assert not form.is_valid()
        assert "nickname" in form.errors

    def test_refuses_a_nickname_longer_than_the_api_allows(self, group: Group) -> None:
        form = PlayerAdminForm(self.filled_in("x" * (Player.NICKNAME_MAX_LENGTH + 1)))

        assert not form.is_valid()
        assert "nickname" in form.errors

    @pytest.mark.parametrize("nickname", ["Comet", "comet", " COMET "])
    def test_refuses_a_nickname_another_player_has_whatever_its_case(
        self, player: Player, nickname: str
    ) -> None:
        form = PlayerAdminForm(self.filled_in(nickname))

        assert not form.is_valid()
        assert form.errors["nickname"] == [PlayerRoster.NICKNAME_TAKEN]
        assert Player.objects.count() == 1

    def test_lets_a_player_keep_their_own_nickname(self, player: Player) -> None:
        form = PlayerAdminForm(
            self.filled_in("Comet", "Europe/London"), instance=player
        )

        assert form.is_valid(), form.errors
        form.save()

        player.refresh_from_db()
        assert (player.nickname, player.time_zone) == ("Comet", "Europe/London")

    def test_changing_a_player_leaves_them_in_their_group(self, player: Player) -> None:
        home = player.group
        Group.objects.create()

        form = PlayerAdminForm(self.filled_in("Comet 2"), instance=player)

        assert form.is_valid(), form.errors
        assert form.save().group == home
