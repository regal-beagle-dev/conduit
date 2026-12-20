from django.conf import settings
from django.contrib import admin
from django.urls import path

from config.api import api

urlpatterns = [
    path("api/v1/", api.urls),
    path(settings.ADMIN_PATH.removeprefix("/"), admin.site.urls),
]
