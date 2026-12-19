import json
from datetime import datetime
from typing import Any

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix
from conduit.core.services import GroupSessions
from conduit.core.slugs import GameSlug
from conduit.core.times import ContractTime
from conduit.players.models import Player
from conduit.players.services import GroupPlayers
from conduit.saves.models import Save


class SaveKeeper:
    MOST_BYTES = 64 * 1024
    TOO_BIG = "A save's data can be 64 KB at most"
    NOT_THEIR_SESSION = "That session belongs to another player"
    ID_REUSED = "That save id was already used for a different save"
    NONE_YET = "This player has no save for that game yet"

    def __init__(self, group_id: str) -> None:
        self.group_id = group_id

    def keep(
        self,
        player_id: str,
        game: str,
        save_id: str,
        session_id: str,
        saved_at: datetime,
        data: Any,
    ) -> Save:
        player = self._player_and_game(player_id, game)
        InvalidId.raise_unless_valid(save_id, IdPrefix.SAVE)
        session = GroupSessions(self.group_id).find(session_id)
        if session.player_id != player.id:
            raise ApiError(422, self.NOT_THEIR_SESSION)
        if self._bytes_in(data) > self.MOST_BYTES:
            raise ApiError(413, self.TOO_BIG)
        save, _ = Save.objects.get_or_create(
            id=save_id,
            defaults={
                "player": player,
                "game": game,
                "session": session,
                "saved_at": ContractTime.no_later_than_now(saved_at),
                "data": data,
            },
        )
        sent = (player.id, game, session.id, data)
        if (save.player_id, save.game, save.session_id, save.data) != sent:
            raise ApiError(422, self.ID_REUSED)
        return self._newest(player, game)

    def current(self, player_id: str, game: str) -> Save:
        player = self._player_and_game(player_id, game)
        newest = self._newest(player, game)
        if newest is None:
            raise ApiError(404, self.NONE_YET)
        return newest

    def _player_and_game(self, player_id: str, game: str) -> Player:
        player = GroupPlayers(self.group_id).find(player_id)
        if not GameSlug.is_valid(game):
            raise ApiError(422, GameSlug.NOT_A_SLUG)
        return player

    @staticmethod
    def _newest(player: Player, game: str) -> Save | None:
        saves = Save.objects.filter(player=player, game=game)
        return saves.order_by("-saved_at", "-created_at").first()

    @staticmethod
    def _bytes_in(data: Any) -> int:
        compact = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
        return len(compact.encode())
