from typing import Any

from django.contrib.admin import AdminSite
from django.db.models import Model
from django.db.models.base import ModelBase


class ArcadeAdminSite(AdminSite):
    site_header = "The Arcade"
    site_title = "The Arcade"
    index_title = "Run the arcade"
    enable_nav_sidebar = False
    LEFT_OUT = frozenset({"auth.Group"})

    def register(
        self,
        model_or_iterable: type[Model] | list[type[Model]],
        admin_class: type | None = None,
        **options: Any,
    ) -> None:
        models = (
            [model_or_iterable]
            if isinstance(model_or_iterable, ModelBase)
            else model_or_iterable
        )
        shown = [model for model in models if model._meta.label not in self.LEFT_OUT]
        if shown:
            super().register(shown, admin_class, **options)
