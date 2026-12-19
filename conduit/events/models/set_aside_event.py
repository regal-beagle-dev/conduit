from django.db import models

from conduit.core.models import TimeStampedModel


class SetAsideEvent(TimeStampedModel):
    run = models.ForeignKey(
        "runs.Run", on_delete=models.PROTECT, related_name="set_aside_events"
    )
    data = models.JSONField(null=True)
    reason = models.CharField(max_length=None)

    def __str__(self) -> str:
        return self.reason
