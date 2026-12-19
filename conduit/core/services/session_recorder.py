from datetime import datetime

from django.db.models import Model

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix
from conduit.core.models import Session
from conduit.core.services.group_scope import GroupScope
from conduit.core.times import ContractTime
from conduit.devices.models import Device
from conduit.players.models import Player


class SessionRecorder:
    TAKEN = "That session already belongs to another player or device"

    def __init__(self, group_id: str) -> None:
        self.group_id = group_id

    def record(
        self, session_id: str, device_id: str, player_id: str, started_at: datetime
    ) -> Session:
        InvalidId.raise_unless_valid(session_id, IdPrefix.SESSION)
        device = self._in_the_group(Device, IdPrefix.DEVICE).find(device_id)
        player = self._in_the_group(Player, IdPrefix.PLAYER).find(player_id)
        session, _ = Session.objects.get_or_create(
            id=session_id,
            defaults={
                "device": device,
                "player": player,
                "started_at": ContractTime.no_later_than_now(started_at),
            },
        )
        if (session.device_id, session.player_id) != (device.id, player.id):
            raise ApiError(422, self.TAKEN)
        return session

    def _in_the_group(self, model: type[Model], prefix: IdPrefix) -> GroupScope:
        return GroupScope(model.objects.filter(group_id=self.group_id), prefix)
