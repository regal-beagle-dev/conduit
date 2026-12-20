from config.database_url import DatabaseUrl

from .base import *
from .base import env

SECRET_KEY = "test-only-not-a-secret"  # noqa: S105
ALLOWED_HOSTS = ["arcade.test"]
ARCADE_ORIGIN = "https://arcade.test"
CSRF_TRUSTED_ORIGINS = [ARCADE_ORIGIN]

# No collectstatic before the tests, so WhiteNoise serves each file from where it lives.
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True

DATABASES = {
    "default": DatabaseUrl(env("DATABASE_URL", default=DatabaseUrl.LOCAL)).as_settings()
}

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
