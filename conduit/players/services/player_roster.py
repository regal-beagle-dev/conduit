from typing import Any

from django.db import IntegrityError, transaction
from django.db.models import Value
from django.db.models.functions import Lower

from conduit.core.errors import ApiError
from conduit.players.models import Player


class PlayerRoster:
    NICKNAME_TAKEN = "Another player already has that nickname"
    MODEL_FIELD_FOR = {
        "nickname": "nickname",
        "avatar": "avatar",
        "timeZone": "time_zone",
    }

    def __init__(self, group_id: str) -> None:
        self.group_id = group_id

    def add(self, nickname: str, avatar: dict[str, Any], time_zone: str) -> Player:
        player = Player(
            group_id=self.group_id,
            nickname=nickname,
            avatar=avatar,
            time_zone=time_zone,
        )
        return self._save(player)

    def change(self, player: Player, changes: dict[str, Any]) -> Player:
        for sent_as, value in changes.items():
            setattr(player, self.MODEL_FIELD_FOR[sent_as], value)
        return self._save(player)

    def _save(self, player: Player) -> Player:
        try:
            with transaction.atomic():
                player.save()
        except IntegrityError as refusal:
            if self.has_another_called(player.nickname, apart_from=player):
                raise ApiError(422, self.NICKNAME_TAKEN) from refusal
            raise
        return player

    def has_another_called(self, nickname: str, apart_from: Player) -> bool:
        others = Player.objects.filter(group_id=self.group_id).exclude(pk=apart_from.pk)
        same_nickname = others.alias(lowered=Lower("nickname")).filter(
            lowered=Lower(Value(nickname))
        )
        return same_nickname.exists()
