import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection

from conduit.groups.models import Group


class TestGroupManager:
    DEVICES_JOINING_AT_ONCE = 8

    @pytest.mark.django_db
    def test_makes_the_home_group_when_there_is_none(self) -> None:
        home = Group.objects.home()

        assert list(Group.objects.all()) == [home]

    @pytest.mark.django_db
    def test_returns_the_same_home_group_every_time(self) -> None:
        assert Group.objects.home() == Group.objects.home()
        assert Group.objects.count() == 1

    @pytest.mark.django_db
    def test_the_home_group_is_the_first_one_made(self) -> None:
        first = Group.objects.create()
        Group.objects.create()

        assert Group.objects.home() == first

    @pytest.mark.django_db(transaction=True)
    def test_devices_joining_an_empty_arcade_at_once_share_one_group(self) -> None:
        all_ready = threading.Barrier(self.DEVICES_JOINING_AT_ONCE)

        def find_home(_: int) -> str:
            all_ready.wait()
            try:
                return Group.objects.home().id
            finally:
                connection.close()

        with ThreadPoolExecutor(self.DEVICES_JOINING_AT_ONCE) as devices:
            homes = set(devices.map(find_home, range(self.DEVICES_JOINING_AT_ONCE)))

        assert len(homes) == 1
        assert Group.objects.count() == 1
