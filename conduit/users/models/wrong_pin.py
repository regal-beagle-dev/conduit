from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel


class WrongPin(TimeStampedModel):
    id = PrefixedIdField(prefix=IdPrefix.WRONG_PIN, auto=True, primary_key=True)

    class Meta:
        constraints = [IdConstraint.for_prefix(IdPrefix.WRONG_PIN)]
