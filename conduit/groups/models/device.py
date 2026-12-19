from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel


class Device(TimeStampedModel):
    id = PrefixedIdField(prefix=IdPrefix.DEVICE, primary_key=True)
    group = models.ForeignKey(
        "groups.Group", on_delete=models.PROTECT, related_name="devices"
    )
    current_player = models.ForeignKey(
        "groups.Player",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.DEVICE)]

    def __str__(self) -> str:
        return self.id
