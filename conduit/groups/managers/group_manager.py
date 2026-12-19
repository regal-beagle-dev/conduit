from typing import TYPE_CHECKING

from django.db import connections, models, transaction

if TYPE_CHECKING:
    from conduit.groups.models import Group


class GroupManager(models.Manager):
    HOME_LOCK_KEY = 20261217

    def home(self) -> Group:
        with transaction.atomic(using=self.db):
            self._wait_for_anyone_else_making_the_home_group()
            return self.order_by("created_at", "id").first() or self.create()

    def _wait_for_anyone_else_making_the_home_group(self) -> None:
        with connections[self.db].cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [self.HOME_LOCK_KEY])
