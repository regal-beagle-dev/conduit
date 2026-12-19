from config.database_url import DatabaseUrl

from .base import *
from .base import env

SECRET_KEY = env("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
ARCADE_ORIGIN = env("ARCADE_ORIGIN")

DATABASES = {"default": DatabaseUrl(env("DATABASE_URL")).as_settings()}
