from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve(strict=True).parent.parent.parent

env = environ.Env()

DEBUG = False
TIME_ZONE = "UTC"
USE_TZ = True
USE_I18N = False

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
APPEND_SLASH = False
DATA_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "conduit.core",
    "conduit.users",
    "conduit.groups",
    "conduit.players",
    "conduit.devices",
    "conduit.runs",
    "conduit.events",
    "conduit.saves",
]

# The order matters: HealthzMiddleware answers before the host is checked, and
# ApiErrorsMiddleware reshapes what CommonMiddleware refuses.
MIDDLEWARE = [
    "conduit.core.middleware.HealthzMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "conduit.core.middleware.ApiErrorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "conduit.core.middleware.OriginMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates"}]

AUTH_USER_MODEL = "users.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{validator}"}
    for validator in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]

DEVICE_COOKIE_NAME = "arcade_device"
DEVICE_COOKIE_MAX_AGE = timedelta(days=30)

FIRST_ADULT_USERNAME = env("FIRST_ADULT_USERNAME", default="")
FIRST_ADULT_PASSWORD = env("FIRST_ADULT_PASSWORD", default="")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "{asctime} {levelname} {name} {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "plain"},
    },
    "root": {
        "handlers": ["console"],
        "level": env("DJANGO_LOG_LEVEL", default="INFO"),
    },
    # Django's own handlers print only while DEBUG is on, so its messages go to root.
    "loggers": {"django": {"handlers": [], "level": "INFO", "propagate": True}},
}
