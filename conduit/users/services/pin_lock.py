import math
from datetime import timedelta

from django.utils import timezone

from conduit.users.models import WrongPin


class PinLock:
    WRONG_PINS = 5
    WITHIN = timedelta(minutes=10)

    def seconds_left(self) -> int:
        now = timezone.now()
        recent = WrongPin.objects.filter(created_at__gt=now - self.WITHIN)
        newest = list(
            recent.order_by("-created_at").values_list("created_at", flat=True)[
                : self.WRONG_PINS
            ]
        )
        if len(newest) < self.WRONG_PINS:
            return 0
        opens_at = newest[-1] + self.WITHIN
        return max(1, math.ceil((opens_at - now).total_seconds()))

    def note_a_wrong_pin(self) -> None:
        WrongPin.objects.create()
