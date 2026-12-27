from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve(strict=True).parent.parent.parent

env = environ.Env()

DEBUG = False
TIME_ZONE = "UTC"
USE_TZ = True
USE_I18N = False
# The admin page shows every time in UTC, as the API sends them, and says so.
FORMAT_MODULE_PATH = ["config.formats"]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
APPEND_SLASH = False
DATA_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "config.arcade_admin_config.ArcadeAdminConfig",
    "conduit.core",
    "conduit.users",
    "conduit.groups",
    "conduit.players",
    "conduit.devices",
    "conduit.runs",
    "conduit.events",
    "conduit.saves",
    "conduit.items",
    "conduit.adjustments",
]

# The order matters: HealthzMiddleware answers before the host is checked, and
# ApiErrorsMiddleware reshapes what CommonMiddleware refuses.
MIDDLEWARE = [
    "conduit.core.middleware.HealthzMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "conduit.core.middleware.ApiErrorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "conduit.core.middleware.OriginMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "conduit" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "conduit" / "static"]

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

# The admin page's two cookies go only to the admin page, as the device's goes only to
# the API.
ADMIN_PATH = "/admin/"
LOGIN_URL = f"{ADMIN_PATH}login/"
SESSION_COOKIE_PATH = ADMIN_PATH
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_PATH = ADMIN_PATH
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Strict"

FIRST_ADMIN_USERNAME = env("FIRST_ADMIN_USERNAME", default="")
FIRST_ADMIN_PASSWORD = env("FIRST_ADMIN_PASSWORD", default="")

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
