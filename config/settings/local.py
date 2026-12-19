from config.database_url import DatabaseUrl

from .base import *
from .base import env

DEBUG = True
SECRET_KEY = env("DJANGO_SECRET_KEY", default="local-only-not-a-secret")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

DATABASES = {
    "default": DatabaseUrl(env("DATABASE_URL", default=DatabaseUrl.LOCAL)).as_settings()
}
