from django.db import models

from conduit.core.models import TimeStampedModel


class SetAsideEvent(TimeStampedModel):
    run = models.ForeignKey(
        "runs.Run", on_delete=models.PROTECT, related_name="set_aside_events"
    )
    data = models.JSONField(null=True)
    reason = models.CharField(max_length=None)

    class Meta:
        verbose_name = "set-aside event"
        verbose_name_plural = "set-aside events"

    def __str__(self) -> str:
        return self.reason

    @property
    def event_id(self) -> str | None:
        claimed = self.data.get("id") if isinstance(self.data, dict) else None
        return claimed if isinstance(claimed, str) else None
