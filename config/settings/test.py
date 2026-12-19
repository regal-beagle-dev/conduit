from config.database_url import DatabaseUrl

from .base import *
from .base import env

SECRET_KEY = "test-only-not-a-secret"  # noqa: S105
ALLOWED_HOSTS = ["arcade.test"]
ARCADE_ORIGIN = "https://arcade.test"

DATABASES = {
    "default": DatabaseUrl(env("DATABASE_URL", default=DatabaseUrl.LOCAL)).as_settings()
}

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
