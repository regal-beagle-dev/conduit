from django.db.models import CheckConstraint, Q

from conduit.core.ids import IdPrefix, PrefixedId


class IdConstraint:
    @staticmethod
    def for_prefix(prefix: IdPrefix | str, field: str = "id") -> CheckConstraint:
        prefix = IdPrefix(prefix)
        return CheckConstraint(
            condition=Q(**{f"{field}__regex": PrefixedId.database_pattern(prefix)}),
            name=f"%(app_label)s_%(class)s_{field}_is_{prefix}",
        )
