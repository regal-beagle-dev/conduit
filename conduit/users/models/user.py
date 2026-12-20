from django.contrib.auth.models import AbstractUser

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix


class User(AbstractUser):
    id = PrefixedIdField(prefix=IdPrefix.USER, auto=True, primary_key=True)

    class Meta(AbstractUser.Meta):
        verbose_name = "adult"
        verbose_name_plural = "adults"
        constraints = [IdConstraint.for_prefix(IdPrefix.USER)]
