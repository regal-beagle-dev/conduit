from typing import Any

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand, CommandError

from conduit.users.services import FirstAdult


class Command(BaseCommand):
    help = (
        "Makes the arcade's first adult from FIRST_ADULT_USERNAME and "
        "FIRST_ADULT_PASSWORD, unless it already has one"
    )

    def handle(self, *args: Any, **options: Any) -> None:
        first = FirstAdult(settings.FIRST_ADULT_USERNAME, settings.FIRST_ADULT_PASSWORD)
        try:
            self.stdout.write(first.ensure())
        except ImproperlyConfigured as refusal:
            raise CommandError(str(refusal)) from refusal
