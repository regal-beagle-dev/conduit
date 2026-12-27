from typing import Any

from django.contrib.admin import AdminSite
from django.db.models import Model
from django.db.models.base import ModelBase
from django.http import HttpRequest
from django.urls import reverse


class ArcadeAdminSite(AdminSite):
    site_header = "The Arcade"
    site_title = "The Arcade"
    index_title = "Run the arcade"
    enable_nav_sidebar = False
    SECTIONS = (
        (
            "The group",
            (
                "players.Player",
                "items.Gift",
                "devices.Device",
                "users.User",
                "adjustments.Setting",
            ),
        ),
        (
            "What was played",
            ("runs.Run", "saves.Save", "items.Purchase", "events.SetAsideEvent"),
        ),
    )
    EVERYTHING_ELSE = "Everything else"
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

    def get_app_list(
        self, request: HttpRequest, app_label: str | None = None
    ) -> list[dict[str, Any]]:
        by_app = super().get_app_list(request, app_label)
        if app_label is not None:
            return by_app
        pages = {
            f"{app['app_label']}.{page['object_name']}": page
            for app in by_app
            for page in app["models"]
        }
        sections = [
            self._section(
                name, [pages.pop(label) for label in labels if label in pages]
            )
            for name, labels in self.SECTIONS
        ]
        sections.append(self._section(self.EVERYTHING_ELSE, list(pages.values())))
        return [section for section in sections if section["models"]]

    def _section(self, name: str, pages: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "name": name,
            "app_label": name.lower().replace(" ", "-"),
            "app_url": reverse("admin:index", current_app=self.name),
            "has_module_perms": True,
            "models": pages,
        }
