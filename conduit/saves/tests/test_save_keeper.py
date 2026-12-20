from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from django.utils import timezone

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.slugs import GameSlug
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.saves.models import Save
from conduit.saves.services import SaveKeeper


@pytest.mark.django_db
class TestSaveKeeper:
    TEN_TO_SEVEN = datetime(2026, 12, 17, 18, 40, 0, tzinfo=UTC)

    @pytest.fixture
    def keeper(self, group: Group) -> SaveKeeper:
        return SaveKeeper(group.id)

    @staticmethod
    def new_id() -> str:
        return PrefixedId.generate(IdPrefix.SAVE)

    def keep(
        self, keeper: SaveKeeper, session: Session, data: Any, **changes: Any
    ) -> Save:
        sent = {
            "player_id": session.player_id,
            "game": "tic-tac-toe",
            "save_id": self.new_id(),
            "session_id": session.id,
            "saved_at": self.TEN_TO_SEVEN,
            "data": data,
            **changes,
        }
        return keeper.keep(**sent)

    def test_keeps_a_save_and_answers_with_the_current_one(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        current = self.keep(keeper, session, {"chapter": "bridge"})

        assert Save.objects.get() == current
        assert (current.player, current.game, current.session, current.data) == (
            session.player,
            "tic-tac-toe",
            session,
            {"chapter": "bridge"},
        )
        assert current.saved_at == self.TEN_TO_SEVEN

    def test_the_newest_save_is_the_current_one(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        self.keep(keeper, session, {"chapter": "gate"})

        current = self.keep(
            keeper,
            session,
            {"chapter": "bridge"},
            saved_at=self.TEN_TO_SEVEN + timedelta(minutes=5),
        )

        assert current.data == {"chapter": "bridge"}
        assert keeper.current(session.player_id, "tic-tac-toe") == current

    def test_an_old_save_sent_late_is_kept_but_does_not_become_current(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        newest = self.keep(keeper, session, {"chapter": "bridge"})

        answered = self.keep(
            keeper,
            session,
            {"chapter": "gate"},
            saved_at=self.TEN_TO_SEVEN - timedelta(days=2),
        )

        assert answered == newest
        assert Save.objects.count() == 2

    def test_of_two_saves_at_the_same_moment_the_one_that_arrived_last_is_current(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        self.keep(keeper, session, {"chapter": "gate"})

        current = self.keep(keeper, session, {"chapter": "bridge"})

        assert current.data == {"chapter": "bridge"}

    def test_when_each_arrived_settles_a_tie_not_where_it_sits_in_the_table(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        gate = self.keep(keeper, session, {"chapter": "gate"})
        self.keep(keeper, session, {"chapter": "bridge"})
        Save.objects.filter(pk=gate.pk).update(
            created_at=timezone.now() + timedelta(hours=1)
        )

        current = keeper.current(session.player_id, "tic-tac-toe")

        assert current.data == {"chapter": "gate"}

    def test_each_game_has_its_own_current_save(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        toes = self.keep(keeper, session, {"wins": 3})
        moria = self.keep(keeper, session, {"chapter": "bridge"}, game="escape-moria")

        assert keeper.current(session.player_id, "tic-tac-toe") == toes
        assert keeper.current(session.player_id, "escape-moria") == moria

    def test_each_player_has_their_own_current_save(
        self, keeper: SaveKeeper, session: Session, device: Device, group: Group
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")
        novas_session = Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=device,
            player=nova,
            started_at=timezone.now(),
        )
        comets = self.keep(keeper, session, {"chapter": "gate"})
        novas = self.keep(keeper, novas_session, {"chapter": "bridge"})

        assert keeper.current(session.player_id, "tic-tac-toe") == comets
        assert keeper.current(nova.id, "tic-tac-toe") == novas

    @pytest.mark.parametrize("anything", [None, 0, False, "", [], {}, [1, {"a": None}]])
    def test_keeps_any_json_a_game_saves(
        self, keeper: SaveKeeper, session: Session, anything: Any
    ) -> None:
        current = self.keep(keeper, session, anything)

        current.refresh_from_db()
        assert current.data == anything

    def test_a_save_in_the_future_is_kept_as_now(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        current = self.keep(
            keeper,
            session,
            {"chapter": "bridge"},
            saved_at=timezone.now() + timedelta(days=365),
        )

        assert abs(timezone.now() - current.saved_at) < timedelta(seconds=5)

    def test_the_same_save_sent_again_changes_nothing(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        save_id = self.new_id()
        self.keep(keeper, session, {"chapter": "bridge"}, save_id=save_id)

        again = self.keep(
            keeper,
            session,
            {"chapter": "bridge"},
            save_id=save_id,
            saved_at=self.TEN_TO_SEVEN + timedelta(hours=1),
        )

        assert Save.objects.count() == 1
        assert again.saved_at == self.TEN_TO_SEVEN

    @pytest.mark.parametrize(
        "changes", [{"data": {"chapter": "gate"}}, {"game": "escape-moria"}]
    )
    def test_refuses_a_different_save_under_a_used_id(
        self, keeper: SaveKeeper, session: Session, changes: dict[str, Any]
    ) -> None:
        save_id = self.new_id()
        self.keep(keeper, session, {"chapter": "bridge"}, save_id=save_id)

        with pytest.raises(ApiError) as refusal:
            self.keep(
                keeper,
                session,
                **{"data": {"chapter": "bridge"}, **changes},
                save_id=save_id,
            )

        assert (refusal.value.status, refusal.value.message) == (
            422,
            SaveKeeper.ID_REUSED,
        )
        assert Save.objects.get().data == {"chapter": "bridge"}

    def test_refuses_a_save_made_in_another_players_session(
        self, keeper: SaveKeeper, session: Session, group: Group
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")

        with pytest.raises(ApiError) as refusal:
            self.keep(keeper, session, {"chapter": "bridge"}, player_id=nova.id)

        assert (refusal.value.status, refusal.value.message) == (
            422,
            SaveKeeper.NOT_THEIR_SESSION,
        )
        assert not Save.objects.exists()

    def test_a_save_whose_session_hasnt_arrived_says_to_send_it_first(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        missing = PrefixedId.generate(IdPrefix.SESSION)

        with pytest.raises(ApiError) as refusal:
            self.keep(keeper, session, {"chapter": "bridge"}, session_id=missing)

        assert refusal.value.status == 404
        assert missing in refusal.value.message
        assert not Save.objects.exists()

    def test_takes_data_of_exactly_64_kb_and_refuses_a_byte_more(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        quotes = 2
        exactly = "x" * (SaveKeeper.MOST_BYTES - quotes)

        self.keep(keeper, session, exactly)
        with pytest.raises(ApiError) as refusal:
            self.keep(keeper, session, exactly + "x")

        assert (refusal.value.status, refusal.value.message) == (
            413,
            SaveKeeper.TOO_BIG,
        )
        assert Save.objects.count() == 1

    def test_counts_bytes_not_characters(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        four_bytes_each = "🚀" * (SaveKeeper.MOST_BYTES // 4)

        with pytest.raises(ApiError) as refusal:
            self.keep(keeper, session, four_bytes_each)

        assert refusal.value.status == 413

    def test_a_player_with_no_save_for_a_game_has_no_current_one(
        self, keeper: SaveKeeper, player: Player
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            keeper.current(player.id, "tic-tac-toe")

        assert (refusal.value.status, refusal.value.message) == (
            404,
            SaveKeeper.NONE_YET,
        )

    def test_another_groups_player_is_no_such_thing(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        with pytest.raises(ApiError) as reading:
            keeper.current(outsider.id, "tic-tac-toe")
        with pytest.raises(ApiError) as writing:
            self.keep(keeper, session, {}, player_id=outsider.id)

        assert (reading.value.status, writing.value.status) == (404, 404)

    def test_refuses_a_game_that_isnt_named_like_a_folder(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        with pytest.raises(ApiError) as refusal:
            self.keep(keeper, session, {}, game="Tic Tac Toe")

        assert (refusal.value.status, refusal.value.message) == (
            422,
            GameSlug.NOT_A_SLUG,
        )

    def test_refuses_ids_of_the_wrong_kind(
        self, keeper: SaveKeeper, session: Session
    ) -> None:
        with pytest.raises(InvalidId):
            self.keep(keeper, session, {}, save_id=session.id)
        with pytest.raises(InvalidId):
            self.keep(keeper, session, {}, session_id=session.player_id)
        with pytest.raises(InvalidId):
            self.keep(keeper, session, {}, player_id=session.id)

        assert not Save.objects.exists()
