from django.conf import settings
from django.db import models

from conduit.core.constraints import IdConstraint
from conduit.core.fields import PrefixedIdField
from conduit.core.ids import IdPrefix
from conduit.core.models import TimeStampedModel
from conduit.core.slugs import GameSlug, SettingKey


class Setting(TimeStampedModel):
    THE_ARCADES_OWN = ""

    id = PrefixedIdField(prefix=IdPrefix.SETTING, auto=True, primary_key=True)
    group = models.ForeignKey(
        "groups.Group", on_delete=models.PROTECT, related_name="settings"
    )
    game = models.CharField(max_length=GameSlug.MAX_LENGTH, blank=True)
    # Null is a setting for everyone. One with a player is for that player alone.
    player = models.ForeignKey(
        "players.Player",
        on_delete=models.PROTECT,
        related_name="settings",
        null=True,
        blank=True,
    )
    key = models.CharField(max_length=SettingKey.MAX_LENGTH)
    # Null is a setting put back to whatever the lobby or the game shipped with.
    value = models.JSONField(null=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="settings_changed",
    )

    class Meta:
        verbose_name = "changed setting"
        verbose_name_plural = "changed settings"
        constraints = [
            IdConstraint.for_prefix(IdPrefix.SETTING),
            models.CheckConstraint(
                condition=models.Q(key__regex=SettingKey.PATTERN),
                name="%(app_label)s_%(class)s_key_is_a_key",
            ),
            models.CheckConstraint(
                condition=models.Q(game="") | models.Q(game__regex=GameSlug.PATTERN),
                name="%(app_label)s_%(class)s_game_is_a_game_or_blank",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.key} ({self.id})"
