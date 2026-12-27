from datetime import timedelta

import pytest
from django.utils import timezone

from conduit.users.models import WrongPin
from conduit.users.services import PinLock


@pytest.mark.django_db
class TestPinLock:
    @staticmethod
    def wrong_pin(minutes_ago: float) -> None:
        wrong = WrongPin.objects.create()
        tried_at = timezone.now() - timedelta(minutes=minutes_ago)
        WrongPin.objects.filter(pk=wrong.pk).update(created_at=tried_at)

    def test_is_open_when_nobody_has_guessed(self) -> None:
        assert PinLock().seconds_left() == 0

    def test_is_open_after_four_wrong_pins(self) -> None:
        for _ in range(4):
            PinLock().note_a_wrong_pin()

        assert PinLock().seconds_left() == 0

    def test_five_wrong_pins_lock_it_for_ten_minutes(self) -> None:
        for _ in range(5):
            PinLock().note_a_wrong_pin()

        assert 590 <= PinLock().seconds_left() <= 600

    def test_it_opens_when_the_oldest_of_the_five_is_ten_minutes_old(self) -> None:
        for minutes_ago in (9, 4, 3, 2, 1):
            self.wrong_pin(minutes_ago)

        assert 50 <= PinLock().seconds_left() <= 60

    def test_a_wrong_pin_from_more_than_ten_minutes_ago_no_longer_counts(self) -> None:
        for minutes_ago in (11, 4, 3, 2, 1):
            self.wrong_pin(minutes_ago)

        assert PinLock().seconds_left() == 0

    def test_never_says_zero_while_it_is_locked(self) -> None:
        for minutes_ago in (9.999, 4, 3, 2, 1):
            self.wrong_pin(minutes_ago)

        assert PinLock().seconds_left() == 1

    def test_noting_a_wrong_pin_keeps_it(self) -> None:
        PinLock().note_a_wrong_pin()

        assert WrongPin.objects.count() == 1
