from django.db import models
from django.utils import timezone

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel


class Device(TimeStampedModel):
    NAME_MAX_LENGTH = 40

    id = PrefixedIdField(prefix=IdPrefix.DEVICE, primary_key=True)
    group = models.ForeignKey(
        "groups.Group", on_delete=models.PROTECT, related_name="devices"
    )
    name = models.CharField(max_length=NAME_MAX_LENGTH, blank=True)
    last_seen_at = models.DateTimeField(default=timezone.now)
    current_player = models.ForeignKey(
        "players.Player",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.DEVICE)]

    def __str__(self) -> str:
        return self.name or self.id

    def mark_seen(self) -> None:
        self.last_seen_at = timezone.now()
        self.save(update_fields=["last_seen_at"])

    def rename(self, name: str) -> None:
        self.name = name
        self.save(update_fields=["name", "updated_at"])
