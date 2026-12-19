import pytest

from conduit.core.errors import ApiError, InvalidId
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.players.services import GroupPlayers


@pytest.mark.django_db
class TestGroupPlayers:
    @pytest.fixture
    def another_groups_player(self) -> Player:
        return Player.objects.create(group=Group.objects.create(), nickname="Vega")

    def test_lists_the_groups_players_in_the_order_they_were_added(
        self, group: Group, another_groups_player: Player
    ) -> None:
        added = [
            Player.objects.create(group=group, nickname=nickname)
            for nickname in ("Zed", "Comet", "Nova")
        ]

        assert list(GroupPlayers(group.id).all()) == added

    def test_finds_a_player_in_the_group(self, group: Group, player: Player) -> None:
        assert GroupPlayers(group.id).find(player.id) == player

    def test_another_groups_player_is_no_such_thing(
        self, group: Group, another_groups_player: Player
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            GroupPlayers(group.id).find(another_groups_player.id)

        assert refusal.value.status == 404
        assert "No such player" in refusal.value.message

    def test_refuses_an_id_that_isnt_a_player_id(
        self, group: Group, device: Device
    ) -> None:
        with pytest.raises(InvalidId):
            GroupPlayers(group.id).find(device.id)
