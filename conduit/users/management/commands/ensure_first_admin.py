from typing import Any

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand, CommandError

from conduit.users.services import FirstAdmin


class Command(BaseCommand):
    help = (
        "Makes the arcade's first admin from FIRST_ADMIN_USERNAME and "
        "FIRST_ADMIN_PASSWORD, unless it already has one"
    )

    def handle(self, *args: Any, **options: Any) -> None:
        first = FirstAdmin(settings.FIRST_ADMIN_USERNAME, settings.FIRST_ADMIN_PASSWORD)
        try:
            self.stdout.write(first.ensure())
        except ImproperlyConfigured as refusal:
            raise CommandError(str(refusal)) from refusal
