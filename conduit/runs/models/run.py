from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel
from conduit.core.slugs import GameSlug


class Run(TimeStampedModel):
    id = PrefixedIdField(prefix=IdPrefix.RUN, primary_key=True)
    session = models.ForeignKey(
        "core.Session", on_delete=models.PROTECT, related_name="runs"
    )
    game = models.CharField(max_length=GameSlug.MAX_LENGTH)
    version = models.CharField(max_length=None)
    started_at = models.DateTimeField()

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.RUN)]

    def __str__(self) -> str:
        return f"{self.game} ({self.id})"
