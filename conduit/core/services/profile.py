from django.db import transaction
from django.utils import timezone

from conduit.core.errors import ApiError
from conduit.core.services.session_recorder import SessionRecorder
from conduit.devices.models import Device
from conduit.players.models import Player


class Profile:
    NOBODY_PLAYING = "Nobody is playing on this device"

    def __init__(self, device: Device) -> None:
        self.device = device

    def player(self) -> Player:
        if self.device.current_player is None:
            raise ApiError(401, self.NOBODY_PLAYING)
        return self.device.current_player

    def start_playing(self, player_id: str, session_id: str) -> Player:
        recorder = SessionRecorder(self.device.group_id)
        with transaction.atomic():
            session = recorder.record(
                session_id, self.device.id, player_id, timezone.now()
            )
            self._seat(session.player)
        return session.player

    def stop_playing(self) -> None:
        self._seat(None)

    def _seat(self, player: Player | None) -> None:
        self.device.current_player = player
        self.device.save(update_fields=["current_player", "updated_at"])
