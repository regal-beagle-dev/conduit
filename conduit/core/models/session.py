from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models.time_stamped_model import TimeStampedModel


class Session(TimeStampedModel):
    id = PrefixedIdField(prefix=IdPrefix.SESSION, primary_key=True)
    device = models.ForeignKey(
        "devices.Device", on_delete=models.PROTECT, related_name="sessions"
    )
    player = models.ForeignKey(
        "players.Player", on_delete=models.PROTECT, related_name="sessions"
    )
    started_at = models.DateTimeField()

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.SESSION)]

    def __str__(self) -> str:
        return self.id
