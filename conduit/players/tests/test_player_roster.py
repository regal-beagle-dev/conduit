import pytest
from django.db import IntegrityError

from conduit.core.errors import ApiError
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.players.services import PlayerRoster


@pytest.mark.django_db
class TestPlayerRoster:
    @staticmethod
    def assert_nickname_taken(refusal: pytest.ExceptionInfo[ApiError]) -> None:
        assert refusal.value.status == 422
        assert refusal.value.message == PlayerRoster.NICKNAME_TAKEN

    def test_adds_a_player_to_the_group(self, group: Group) -> None:
        player = PlayerRoster(group.id).add("Comet", {}, "UTC")

        assert PrefixedId.is_valid(player.id, IdPrefix.PLAYER)
        assert (player.group, player.nickname, player.avatar) == (group, "Comet", {})
        assert player.time_zone == "UTC"
        assert Player.objects.get() == player

    @pytest.mark.parametrize("nickname", ["Comet", "comet", "COMET"])
    def test_refuses_a_nickname_another_player_has_whatever_its_case(
        self, group: Group, player: Player, nickname: str
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            PlayerRoster(group.id).add(nickname, {}, "UTC")

        self.assert_nickname_taken(refusal)
        assert Player.objects.count() == 1

    def test_lets_another_group_use_the_same_nickname(self, player: Player) -> None:
        another_group = Group.objects.create()

        twin = PlayerRoster(another_group.id).add(player.nickname, {}, "UTC")

        assert twin.nickname == player.nickname

    def test_changes_only_what_it_is_given(self, group: Group, player: Player) -> None:
        changed = PlayerRoster(group.id).change(player, {"nickname": "Nova"})

        player.refresh_from_db()
        assert changed == player
        assert (player.nickname, player.avatar) == ("Nova", {})

    def test_changes_a_time_zone_sent_under_its_wire_name(
        self, group: Group, player: Player
    ) -> None:
        PlayerRoster(group.id).change(player, {"timeZone": "America/New_York"})

        player.refresh_from_db()
        assert player.time_zone == "America/New_York"

    def test_changes_nothing_when_given_nothing(
        self, group: Group, player: Player
    ) -> None:
        PlayerRoster(group.id).change(player, {})

        player.refresh_from_db()
        assert player.nickname == "Comet"

    def test_lets_a_player_change_the_case_of_their_own_nickname(
        self, group: Group, player: Player
    ) -> None:
        PlayerRoster(group.id).change(player, {"nickname": "COMET"})

        player.refresh_from_db()
        assert player.nickname == "COMET"

    def test_refuses_to_change_to_a_nickname_another_player_has(
        self, group: Group, player: Player
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")

        with pytest.raises(ApiError) as refusal:
            PlayerRoster(group.id).change(nova, {"nickname": "comet"})

        self.assert_nickname_taken(refusal)
        nova.refresh_from_db()
        assert nova.nickname == "Nova"

    def test_leaves_any_other_refusal_by_the_database_alone(
        self, group: Group, player: Player
    ) -> None:
        with pytest.raises(IntegrityError):
            PlayerRoster(group.id).change(player, {"avatar": None})

    @pytest.mark.parametrize("nickname", ["Comet", "comet", "COMET"])
    def test_knows_when_another_player_has_a_nickname(
        self, group: Group, player: Player, nickname: str
    ) -> None:
        newcomer = Player(group=group)

        assert PlayerRoster(group.id).has_another_called(nickname, newcomer)

    def test_a_players_own_nickname_isnt_someone_elses(
        self, group: Group, player: Player
    ) -> None:
        assert not PlayerRoster(group.id).has_another_called("Comet", player)

    def test_a_nickname_in_another_group_isnt_taken_here(self, player: Player) -> None:
        another_group = Group.objects.create()
        newcomer = Player(group=another_group)

        assert not PlayerRoster(another_group.id).has_another_called("Comet", newcomer)
