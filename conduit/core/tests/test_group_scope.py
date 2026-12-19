import pytest

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.services import GroupScope
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestGroupScope:
    @pytest.fixture
    def scope(self, group: Group) -> GroupScope:
        return GroupScope(Player.objects.filter(group=group), IdPrefix.PLAYER)

    @pytest.fixture
    def another_groups_player(self) -> Player:
        return Player.objects.create(group=Group.objects.create(), nickname="Vega")

    @staticmethod
    def assert_no_such_thing(refusal: pytest.ExceptionInfo[ApiError]) -> None:
        assert refusal.value.status == 404
        assert refusal.value.message == (
            "No such player, or it belongs to another group"
        )

    def test_lists_only_what_is_in_the_group_in_the_order_it_was_added(
        self, scope: GroupScope, group: Group, another_groups_player: Player
    ) -> None:
        added = [
            Player.objects.create(group=group, nickname=nickname)
            for nickname in ("Zed", "Comet", "Nova")
        ]

        assert list(scope.all()) == added

    def test_finds_a_thing_in_the_group(
        self, scope: GroupScope, player: Player
    ) -> None:
        assert scope.find(player.id) == player

    def test_a_thing_that_doesnt_exist_is_no_such_thing(
        self, scope: GroupScope
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            scope.find(PrefixedId.generate(IdPrefix.PLAYER))

        self.assert_no_such_thing(refusal)

    def test_another_groups_thing_is_no_such_thing(
        self, scope: GroupScope, another_groups_player: Player
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            scope.find(another_groups_player.id)

        self.assert_no_such_thing(refusal)

    @pytest.mark.parametrize(
        "wrong_kind", ["Comet", PrefixedId.generate(IdPrefix.DEVICE)]
    )
    def test_refuses_an_id_of_the_wrong_kind(
        self, scope: GroupScope, wrong_kind: str
    ) -> None:
        with pytest.raises(InvalidId):
            scope.find(wrong_kind)
