from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel
from conduit.groups.managers import GroupManager


class Group(TimeStampedModel):
    id = PrefixedIdField(prefix=IdPrefix.GROUP, auto=True, primary_key=True)

    objects = GroupManager()

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.GROUP)]

    def __str__(self) -> str:
        return self.id
