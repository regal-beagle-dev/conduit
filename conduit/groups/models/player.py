from django.db import models
from django.db.models.functions import Lower

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel


class Player(TimeStampedModel):
    NICKNAME_MAX_LENGTH = 20

    id = PrefixedIdField(prefix=IdPrefix.PLAYER, auto=True, primary_key=True)
    group = models.ForeignKey(
        "groups.Group", on_delete=models.PROTECT, related_name="players"
    )
    nickname = models.CharField(max_length=NICKNAME_MAX_LENGTH)
    avatar = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            IdConstraint.for_prefix(IdPrefix.PLAYER),
            models.UniqueConstraint(
                Lower("nickname"),
                "group",
                name="%(app_label)s_%(class)s_nickname_unique_in_group",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.nickname} ({self.id})"
