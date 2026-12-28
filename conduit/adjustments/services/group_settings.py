from django.db import transaction
from django.db.models import QuerySet

from conduit.adjustments.models import Setting
from conduit.core.errors import ApiError
from conduit.core.slugs import GameSlug
from conduit.players.models import Player
from conduit.users.models import User


class GroupSettings:
    MOST_AT_ONCE = 100
    TOO_MANY = f"At most {MOST_AT_ONCE} settings can be changed in one request"

    def __init__(
        self,
        group_id: str,
        game: str = Setting.THE_ARCADES_OWN,
        player: Player | None = None,
    ) -> None:
        if game and not GameSlug.is_valid(game):
            raise ApiError(422, GameSlug.NOT_A_SLUG)
        self.group_id = group_id
        self.game = game
        self.player = player

    def in_force(self) -> dict[str, int | str]:
        latest = self._kept().order_by("key", "-created_at").distinct("key")
        return {each.key: each.value for each in latest if each.value is not None}

    def change(
        self, changes: dict[str, int | str | None], by: User
    ) -> dict[str, int | str]:
        if len(changes) > self.MOST_AT_ONCE:
            raise ApiError(413, self.TOO_MANY)
        with transaction.atomic():
            now = self.in_force()
            Setting.objects.bulk_create(
                Setting(
                    group_id=self.group_id,
                    game=self.game,
                    player=self.player,
                    key=key,
                    value=value,
                    changed_by=by,
                )
                for key, value in changes.items()
                if self._differs(now.get(key), value)
            )
        return self.in_force()

    def _kept(self) -> QuerySet[Setting]:
        return Setting.objects.filter(
            group_id=self.group_id, game=self.game, player=self.player
        )

    @staticmethod
    def _differs(now: int | str | None, wanted: int | str | None) -> bool:
        return type(now) is not type(wanted) or now != wanted
