from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel


class Event(TimeStampedModel):
    ANSWER = "answer"
    AWARD = "award"
    FINISH = "finish"
    POINTS = "points"

    id = PrefixedIdField(prefix=IdPrefix.EVENT, primary_key=True)
    run = models.ForeignKey("runs.Run", on_delete=models.PROTECT, related_name="events")
    seq = models.PositiveIntegerField()
    at = models.DateTimeField()
    type = models.CharField(max_length=None)
    data = models.JSONField()

    class Meta:
        constraints = [
            IdConstraint.for_prefix(IdPrefix.EVENT),
            models.UniqueConstraint(
                fields=["run", "seq"], name="%(app_label)s_%(class)s_one_per_seq"
            ),
            models.CheckConstraint(
                condition=models.Q(seq__gte=1),
                name="%(app_label)s_%(class)s_seq_counts_from_1",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.type} {self.seq} ({self.id})"
