from django.contrib.auth.models import AbstractUser
from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix


class User(AbstractUser):
    ADMIN = {"is_staff": True, "is_superuser": True}

    id = PrefixedIdField(prefix=IdPrefix.USER, auto=True, primary_key=True)
    pin_hash = models.CharField(max_length=128, blank=True)

    class Meta(AbstractUser.Meta):
        constraints = [IdConstraint.for_prefix(IdPrefix.USER)]

    @property
    def is_admin(self) -> bool:
        return self.is_staff and self.is_superuser

    @is_admin.setter
    def is_admin(self, allowed: bool) -> None:
        self.is_staff = allowed
        self.is_superuser = allowed
