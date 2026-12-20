from config.database_url import DatabaseUrl

from .base import *
from .base import env

SECRET_KEY = env("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
ARCADE_ORIGIN = env("ARCADE_ORIGIN")
# The gateway talks to conduit over plain HTTP, so Django has to be told the admin
# page's forms really are sent from the arcade's own address.
CSRF_TRUSTED_ORIGINS = [ARCADE_ORIGIN]

STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    }
}

DATABASES = {"default": DatabaseUrl(env("DATABASE_URL")).as_settings()}
