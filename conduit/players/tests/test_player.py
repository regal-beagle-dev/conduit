from zoneinfo import ZoneInfo

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestPlayer:
    def test_gets_a_plr_id(self, player: Player) -> None:
        assert PrefixedId.is_valid(player.id, IdPrefix.PLAYER)

    def test_is_called_by_its_nickname(self, player: Player) -> None:
        assert str(player) == "Comet"

    def test_starts_with_an_empty_avatar(self, player: Player) -> None:
        assert player.avatar == {}

    def test_counts_its_days_in_utc_until_told_otherwise(self, player: Player) -> None:
        assert player.time_zone == "UTC"
        assert player.zone == ZoneInfo("UTC")

    def test_knows_its_time_zone_as_a_zone(self, player: Player) -> None:
        player.time_zone = "America/New_York"

        assert player.zone == ZoneInfo("America/New_York")

    def test_belongs_to_its_group(self, player: Player, group: Group) -> None:
        assert list(group.players.all()) == [player]

    def test_keeps_its_group_from_being_deleted(
        self, player: Player, group: Group
    ) -> None:
        with pytest.raises(ProtectedError):
            group.delete()

    def test_the_database_refuses_a_nickname_another_player_in_the_group_has(
        self, player: Player, group: Group
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="nickname_unique_in_group"),
            transaction.atomic(),
        ):
            Player.objects.create(group=group, nickname=player.nickname.upper())

    def test_the_database_lets_another_group_use_the_same_nickname(
        self, player: Player
    ) -> None:
        twin = Player.objects.create(
            group=Group.objects.create(), nickname=player.nickname
        )

        assert twin.nickname == player.nickname

    def test_the_database_refuses_an_id_of_another_kind(self, group: Group) -> None:
        device_id = PrefixedId.generate(IdPrefix.DEVICE)

        with (
            pytest.raises(IntegrityError, match="players_player_id_is_plr"),
            transaction.atomic(),
        ):
            Player.objects.create(id=device_id, group=group, nickname="Comet")
