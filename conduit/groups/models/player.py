from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel


class Player(TimeStampedModel):
    id = PrefixedIdField(prefix=IdPrefix.PLAYER, auto=True, primary_key=True)
    group = models.ForeignKey(
        "groups.Group", on_delete=models.PROTECT, related_name="players"
    )
    nickname = models.CharField(max_length=None)
    avatar = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.PLAYER)]

    def __str__(self) -> str:
        return f"{self.nickname} ({self.id})"
