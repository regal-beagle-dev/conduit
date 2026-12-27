from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel
from conduit.core.slugs import ItemSlug


class Purchase(TimeStampedModel):
    LEAST_COST = 1
    MOST_COST = 10_000

    id = PrefixedIdField(prefix=IdPrefix.PURCHASE, auto=True, primary_key=True)
    player = models.ForeignKey(
        "players.Player", on_delete=models.PROTECT, related_name="purchases"
    )
    item = models.CharField(max_length=ItemSlug.MAX_LENGTH)
    cost = models.PositiveIntegerField()

    class Meta:
        constraints = [
            IdConstraint.for_prefix(IdPrefix.PURCHASE),
            models.CheckConstraint(
                condition=models.Q(item__regex=ItemSlug.PATTERN),
                name="%(app_label)s_%(class)s_item_is_an_item",
            ),
            models.CheckConstraint(
                condition=models.Q(cost__gte=1, cost__lte=10_000),
                name="%(app_label)s_%(class)s_cost_is_1_to_10000",
            ),
            models.UniqueConstraint(
                fields=["player", "item"],
                name="%(app_label)s_%(class)s_bought_once",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.item} for {self.cost} ({self.id})"
