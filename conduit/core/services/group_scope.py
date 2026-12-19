from django.db.models import Model, QuerySet

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix


class GroupScope:
    NO_SUCH = "No such {thing}, or it belongs to another group"

    def __init__(self, in_group: QuerySet, prefix: IdPrefix) -> None:
        self.in_group = in_group
        self.prefix = prefix

    def all(self) -> QuerySet:
        return self.in_group.order_by("created_at", "id")

    def find(self, wanted_id: str) -> Model:
        InvalidId.raise_unless_valid(wanted_id, self.prefix)
        found = self.in_group.filter(pk=wanted_id).first()
        if found is None:
            thing = self.prefix.name.lower()
            raise ApiError(404, self.NO_SUCH.format(thing=thing, id=wanted_id))
        return found
