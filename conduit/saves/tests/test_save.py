from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.players.models import Player
from conduit.saves.models import Save


@pytest.mark.django_db
class TestSave:
    @staticmethod
    def keep(session: Session, **fields: object) -> Save:
        return Save.objects.create(
            **{
                "id": PrefixedId.generate(IdPrefix.SAVE),
                "player": session.player,
                "game": "tic-tac-toe",
                "session": session,
                "saved_at": timezone.now(),
                "data": {"chapter": "bridge"},
                **fields,
            }
        )

    def test_is_one_version_of_a_players_save_for_a_game(
        self, session: Session, player: Player
    ) -> None:
        save = self.keep(session)

        assert list(player.saves.all()) == [save]
        assert str(save) == f"tic-tac-toe ({save.id})"

    @pytest.mark.parametrize(
        "anything", [{"chapter": "bridge"}, [1, 2, 3], "text", 42, True, None]
    )
    def test_keeps_any_json_a_game_saves(
        self, session: Session, anything: object
    ) -> None:
        save = self.keep(session, data=anything)

        save.refresh_from_db()
        assert save.data == anything

    def test_every_version_is_kept(self, session: Session) -> None:
        older = self.keep(session, saved_at=timezone.now() - timedelta(hours=1))
        newer = self.keep(session)

        assert set(Save.objects.all()) == {older, newer}

    def test_is_not_given_an_id_by_the_api(self) -> None:
        assert Save().id == ""

    def test_the_database_refuses_an_id_of_another_kind(self, session: Session) -> None:
        with (
            pytest.raises(IntegrityError, match="saves_save_id_is_sav"),
            transaction.atomic(),
        ):
            self.keep(session, id=PrefixedId.generate(IdPrefix.RUN))

    def test_keeps_its_player_and_session_from_being_deleted(
        self, session: Session, player: Player
    ) -> None:
        self.keep(session)

        with pytest.raises(ProtectedError):
            session.delete()
        with pytest.raises(ProtectedError):
            player.delete()
