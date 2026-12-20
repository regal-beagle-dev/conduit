from io import StringIO

import pytest
from django.conf import Settings
from django.core.management import call_command
from django.core.management.base import CommandError

from conduit.users.models import User
from conduit.users.services import FirstAdmin


@pytest.mark.django_db
class TestEnsureFirstAdmin:
    @staticmethod
    def run() -> str:
        said = StringIO()
        call_command("ensure_first_admin", stdout=said)
        return said.getvalue().strip()

    def test_makes_the_admin_the_settings_name(self, settings: Settings) -> None:
        settings.FIRST_ADMIN_USERNAME = "curtis"
        settings.FIRST_ADMIN_PASSWORD = "a-long-made-up-phrase"

        said = self.run()

        assert said == "Made curtis the arcade's first admin"
        assert User.objects.get().username == "curtis"

    def test_can_run_every_time_the_container_starts(self, settings: Settings) -> None:
        settings.FIRST_ADMIN_USERNAME = "curtis"
        settings.FIRST_ADMIN_PASSWORD = "a-long-made-up-phrase"

        self.run()
        said_the_second_time = self.run()

        assert said_the_second_time == FirstAdmin.ALREADY_THERE
        assert User.objects.count() == 1

    def test_with_nothing_set_it_says_how_to_make_one(self) -> None:
        assert self.run() == FirstAdmin.NOT_ASKED_FOR
        assert not User.objects.exists()

    def test_stops_the_start_when_the_settings_cant_be_used(
        self, settings: Settings
    ) -> None:
        settings.FIRST_ADMIN_USERNAME = "curtis"
        settings.FIRST_ADMIN_PASSWORD = ""

        with pytest.raises(CommandError) as refusal:
            self.run()

        assert str(refusal.value) == FirstAdmin.HALF_SET

    def test_never_prints_the_password(self, settings: Settings) -> None:
        settings.FIRST_ADMIN_USERNAME = "curtis"
        settings.FIRST_ADMIN_PASSWORD = "a-long-made-up-phrase"

        assert "a-long-made-up-phrase" not in self.run()
