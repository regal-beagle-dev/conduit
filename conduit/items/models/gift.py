from django.conf import settings
from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel
from conduit.core.slugs import ItemSlug


class Gift(TimeStampedModel):
    NOTE_MAX_LENGTH = 200

    id = PrefixedIdField(prefix=IdPrefix.GIFT, auto=True, primary_key=True)
    player = models.ForeignKey(
        "players.Player", on_delete=models.PROTECT, related_name="gifts"
    )
    item = models.CharField(max_length=ItemSlug.MAX_LENGTH)
    note = models.CharField(max_length=NOTE_MAX_LENGTH)
    given_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gifts"
    )

    class Meta:
        constraints = [
            IdConstraint.for_prefix(IdPrefix.GIFT),
            models.CheckConstraint(
                condition=models.Q(item__regex=ItemSlug.PATTERN),
                name="%(app_label)s_%(class)s_item_is_an_item",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.item} ({self.id})"
