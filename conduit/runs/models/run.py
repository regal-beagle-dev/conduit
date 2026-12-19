from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel


class Run(TimeStampedModel):
    GAME_MAX_LENGTH = 63

    id = PrefixedIdField(prefix=IdPrefix.RUN, primary_key=True)
    session = models.ForeignKey(
        "core.Session", on_delete=models.PROTECT, related_name="runs"
    )
    game = models.CharField(max_length=GAME_MAX_LENGTH)
    version = models.CharField(max_length=None)
    started_at = models.DateTimeField()

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.RUN)]

    def __str__(self) -> str:
        return f"{self.game} ({self.id})"
