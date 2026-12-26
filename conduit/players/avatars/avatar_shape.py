import re

from conduit.core.slugs import ItemSlug


class AvatarShape:
    MAX_SLOTS = 20
    EXAMPLE = {"head": {"item": ItemSlug.EXAMPLE, "color": "#6a3fa0"}}
    NOT_AN_OBJECT = "avatar must be an object"
    TOO_MANY_SLOTS = f"avatar can have at most {MAX_SLOTS} slots"
    NOT_A_SLOT = "avatar.{slot} isn't a slot: a slot's name is lowercase letters"
    NO_ITEM = "avatar.{slot} needs an item"
    NOT_AN_ITEM = "avatar.{slot}.item must be an item's id, such as " + ItemSlug.EXAMPLE
    WRONG_SLOT = "avatar.{slot}.item must start with its slot, as {slot}.<name>"
    NOT_A_COLOR = "avatar.{slot}.color must be # and six hex digits, such as #6a3fa0"

    _SLOT = re.compile(r"[a-z]+")
    _COLOR = re.compile(r"#[0-9a-fA-F]{6}")

    def __init__(self, sent: object) -> None:
        self.sent = sent

    def checked(self) -> dict[str, dict[str, str]]:
        if not isinstance(self.sent, dict):
            raise ValueError(self.NOT_AN_OBJECT)
        if len(self.sent) > self.MAX_SLOTS:
            raise ValueError(self.TOO_MANY_SLOTS)
        return {slot: self._worn_in(slot, worn) for slot, worn in self.sent.items()}

    def _worn_in(self, slot: object, worn: object) -> dict[str, str]:
        if not isinstance(slot, str) or not self._SLOT.fullmatch(slot):
            raise ValueError(self.NOT_A_SLOT.format(slot=slot))
        if not isinstance(worn, dict) or "item" not in worn:
            raise ValueError(self.NO_ITEM.format(slot=slot))
        item_slot = ItemSlug.slot_of(worn["item"])
        if item_slot is None:
            raise ValueError(self.NOT_AN_ITEM.format(slot=slot))
        if item_slot != slot:
            raise ValueError(self.WRONG_SLOT.format(slot=slot))
        if "color" not in worn:
            return {"item": worn["item"]}
        return {"item": worn["item"], "color": self._color_of(slot, worn["color"])}

    def _color_of(self, slot: str, color: object) -> str:
        if not isinstance(color, str) or not self._COLOR.fullmatch(color):
            raise ValueError(self.NOT_A_COLOR.format(slot=slot))
        return color
