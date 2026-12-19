from django.db import transaction
from django.utils import timezone

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix
from conduit.core.models import Session
from conduit.core.services.group_scope import GroupScope
from conduit.devices.models import Device
from conduit.players.models import Player


class Profile:
    NOBODY_PLAYING = "Nobody is playing on this device"
    SESSION_TAKEN = "That session already belongs to another player or device"

    def __init__(self, device: Device) -> None:
        self.device = device

    def player(self) -> Player:
        if self.device.current_player is None:
            raise ApiError(401, self.NOBODY_PLAYING)
        return self.device.current_player

    def start_playing(self, player_id: str, session_id: str) -> Player:
        player = self._players_in_the_group().find(player_id)
        InvalidId.raise_unless_valid(session_id, IdPrefix.SESSION)
        with transaction.atomic():
            self._record_session(session_id, player)
            self._seat(player)
        return player

    def stop_playing(self) -> None:
        self._seat(None)

    def _players_in_the_group(self) -> GroupScope:
        players = Player.objects.filter(group_id=self.device.group_id)
        return GroupScope(players, IdPrefix.PLAYER)

    def _record_session(self, session_id: str, player: Player) -> None:
        session, _ = Session.objects.get_or_create(
            id=session_id,
            defaults={
                "device": self.device,
                "player": player,
                "started_at": timezone.now(),
            },
        )
        if (session.device_id, session.player_id) != (self.device.id, player.id):
            raise ApiError(422, self.SESSION_TAKEN)

    def _seat(self, player: Player | None) -> None:
        self.device.current_player = player
        self.device.save(update_fields=["current_player", "updated_at"])
