from typing import Any

from conduit.core.slugs import ItemSlug


class AwardReading:
    def __init__(self, data: Any) -> None:
        self.data = data if isinstance(data, dict) else {}

    @property
    def item(self) -> str | None:
        item = self.data.get("item")
        return item if ItemSlug.is_valid(item) else None
