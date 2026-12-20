import os
import subprocess
import sys

import pytest
from django.conf import settings


class TestProductionSettings:
    ENVIRONMENT = {
        "DJANGO_SETTINGS_MODULE": "config.settings.production",
        "DJANGO_SECRET_KEY": "a-secret-from-the-environment",
        "DJANGO_ALLOWED_HOSTS": "arcade.regalbeagle.dev,conduit",
        "ARCADE_ORIGIN": "https://arcade.regalbeagle.dev",
        "DATABASE_URL": "postgres://someone:hunter2@db.internal:6543/arcade",
    }
    PRINT_SETTINGS = """
from django.conf import settings
database = settings.DATABASES["default"]
print(settings.SECRET_KEY, settings.DEBUG, ",".join(settings.ALLOWED_HOSTS))
print(settings.ARCADE_ORIGIN)
print(database["ENGINE"], database["USER"], database["PASSWORD"], database["HOST"],
      database["PORT"], database["NAME"], database["OPTIONS"]["connect_timeout"])
print(",".join(settings.CSRF_TRUSTED_ORIGINS), settings.SESSION_COOKIE_SECURE,
      settings.CSRF_COOKIE_SECURE)
print(settings.STORAGES["staticfiles"]["BACKEND"])
print(repr(settings.FIRST_ADMIN_USERNAME), repr(settings.FIRST_ADMIN_PASSWORD))
"""

    @classmethod
    def load_in_a_fresh_python(
        cls, environment: dict[str, str]
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(  # noqa: S603
            [sys.executable, "-c", cls.PRINT_SETTINGS],
            env={"PATH": os.environ["PATH"], **environment},
            cwd=settings.BASE_DIR,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_come_from_the_environment(self) -> None:
        loaded = self.load_in_a_fresh_python(self.ENVIRONMENT)

        assert loaded.returncode == 0, loaded.stderr
        assert loaded.stdout.splitlines() == [
            "a-secret-from-the-environment False arcade.regalbeagle.dev,conduit",
            "https://arcade.regalbeagle.dev",
            "django.db.backends.postgresql someone hunter2 db.internal 6543 arcade 3",
            "https://arcade.regalbeagle.dev True True",
            "whitenoise.storage.CompressedManifestStaticFilesStorage",
            "'' ''",
        ]

    def test_take_the_first_admin_from_the_environment_when_it_is_there(self) -> None:
        asked_for = {
            **self.ENVIRONMENT,
            "FIRST_ADMIN_USERNAME": "curtis",
            "FIRST_ADMIN_PASSWORD": "a-long-made-up-phrase",
        }

        loaded = self.load_in_a_fresh_python(asked_for)

        assert loaded.returncode == 0, loaded.stderr
        assert loaded.stdout.splitlines()[-1] == "'curtis' 'a-long-made-up-phrase'"

    @pytest.mark.parametrize(
        "missing",
        ["DJANGO_SECRET_KEY", "DJANGO_ALLOWED_HOSTS", "ARCADE_ORIGIN", "DATABASE_URL"],
    )
    def test_refuse_to_load_without_a_variable(self, missing: str) -> None:
        environment = {
            name: value for name, value in self.ENVIRONMENT.items() if name != missing
        }

        loaded = self.load_in_a_fresh_python(environment)

        assert loaded.returncode != 0
        assert missing in loaded.stderr
