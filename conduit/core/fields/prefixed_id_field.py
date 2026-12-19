from functools import partial
from typing import Any

from django.core.exceptions import ValidationError
from django.db import models

from conduit.core.ids import IdPrefix, PrefixedId


class PrefixedIdField(models.CharField):
    description = "An id made of a prefix and 24 random letters and digits"

    MIGRATION_PATH = "conduit.core.fields.PrefixedIdField"
    DERIVED_OPTIONS = ("max_length", "default", "editable")

    def __init__(
        self,
        *args: Any,
        prefix: IdPrefix | str,
        auto: bool = False,
        **kwargs: Any,
    ) -> None:
        self.prefix = IdPrefix(prefix)
        self.auto = auto
        kwargs["max_length"] = PrefixedId.LENGTH
        if auto:
            kwargs["default"] = partial(PrefixedId.generate, self.prefix)
            kwargs["editable"] = False
        super().__init__(*args, **kwargs)

    def deconstruct(self) -> tuple[str, str, list[Any], dict[str, Any]]:
        name, _, args, kwargs = super().deconstruct()
        for option in self.DERIVED_OPTIONS:
            kwargs.pop(option, None)
        kwargs["prefix"] = self.prefix.value
        if self.auto:
            kwargs["auto"] = True
        return name, self.MIGRATION_PATH, args, kwargs

    def validate(self, value: Any, model_instance: models.Model | None) -> None:
        super().validate(value, model_instance)
        if not PrefixedId.is_valid(value, self.prefix):
            raise ValidationError(
                "“%(value)s” is not a %(prefix)s_ id",
                code="invalid_id",
                params={"value": value, "prefix": self.prefix.value},
            )
