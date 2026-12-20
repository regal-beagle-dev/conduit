from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel
from conduit.core.slugs import GameSlug


class Save(TimeStampedModel):
    NEWEST_FIRST = ("-saved_at", "-created_at")

    id = PrefixedIdField(prefix=IdPrefix.SAVE, primary_key=True)
    player = models.ForeignKey(
        "players.Player", on_delete=models.PROTECT, related_name="saves"
    )
    game = models.CharField(max_length=GameSlug.MAX_LENGTH)
    session = models.ForeignKey(
        "core.Session", on_delete=models.PROTECT, related_name="saves"
    )
    saved_at = models.DateTimeField()
    data = models.JSONField(null=True)

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.SAVE)]
        indexes = [
            models.Index(
                fields=["player", "game", "-saved_at", "-created_at"],
                name="%(app_label)s_%(class)s_newest_first",
            )
        ]

    def __str__(self) -> str:
        return f"{self.game} ({self.id})"
