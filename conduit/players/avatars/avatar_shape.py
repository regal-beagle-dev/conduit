import re

from conduit.core.slugs import ItemSlug


class AvatarShape:
    MAX_SLOTS = 20
    SIZED_SLOT = "body"
    SIZES = ("tall", "wide")
    SMALLEST = 50
    BIGGEST = 200
    NUMBER = "number"
    HIGHEST_NUMBER = 99
    EXAMPLE = {"head": {"item": ItemSlug.EXAMPLE, "color": "#6a3fa0"}}
    NOT_AN_OBJECT = "avatar must be an object"
    TOO_MANY_SLOTS = f"avatar can have at most {MAX_SLOTS} slots"
    NOT_A_SLOT = "avatar.{slot} isn't a slot: a slot's name is lowercase letters"
    NO_ITEM = "avatar.{slot} needs an item"
    NOT_AN_ITEM = "avatar.{slot}.item must be an item's id, such as " + ItemSlug.EXAMPLE
    WRONG_SLOT = "avatar.{slot}.item must start with its slot, as {slot}.<name>"
    NOT_A_COLOR = "avatar.{slot}.color must be # and six hex digits, such as #6a3fa0"
    NOT_A_SIZE = (
        f"avatar.{{slot}}.{{size}} must be a whole number from {SMALLEST} to {BIGGEST}"
    )
    NOT_SIZED = "avatar.{slot} can't have {size}: only the body has a size"
    NOT_A_NUMBER = (
        f"avatar.{{slot}}.number must be a whole number from 0 to {HIGHEST_NUMBER}"
    )
    NOT_NUMBERED = "avatar.{slot} can't have number: only the body has a number"

    _SLOT = re.compile(r"[a-z]+")
    _COLOR = re.compile(r"#[0-9a-fA-F]{6}")

    def __init__(self, sent: object) -> None:
        self.sent = sent

    def checked(self) -> dict[str, dict[str, str | int]]:
        if not isinstance(self.sent, dict):
            raise ValueError(self.NOT_AN_OBJECT)
        if len(self.sent) > self.MAX_SLOTS:
            raise ValueError(self.TOO_MANY_SLOTS)
        return {slot: self._worn_in(slot, worn) for slot, worn in self.sent.items()}

    def _worn_in(self, slot: object, worn: object) -> dict[str, str | int]:
        if not isinstance(slot, str) or not self._SLOT.fullmatch(slot):
            raise ValueError(self.NOT_A_SLOT.format(slot=slot))
        if not isinstance(worn, dict) or "item" not in worn:
            raise ValueError(self.NO_ITEM.format(slot=slot))
        item_slot = ItemSlug.slot_of(worn["item"])
        if item_slot is None:
            raise ValueError(self.NOT_AN_ITEM.format(slot=slot))
        if item_slot != slot:
            raise ValueError(self.WRONG_SLOT.format(slot=slot))
        kept: dict[str, str | int] = {"item": worn["item"]}
        if "color" in worn:
            kept["color"] = self._color_of(slot, worn["color"])
        for size in self.SIZES:
            if size in worn:
                kept[size] = self._size_of(slot, size, worn[size])
        if self.NUMBER in worn:
            kept[self.NUMBER] = self._number_of(slot, worn[self.NUMBER])
        return kept

    def _color_of(self, slot: str, color: object) -> str:
        if not isinstance(color, str) or not self._COLOR.fullmatch(color):
            raise ValueError(self.NOT_A_COLOR.format(slot=slot))
        return color

    def _size_of(self, slot: str, size: str, percent: object) -> int:
        if slot != self.SIZED_SLOT:
            raise ValueError(self.NOT_SIZED.format(slot=slot, size=size))
        # True is a whole number to Python, and isn't one here.
        if not isinstance(percent, int) or isinstance(percent, bool):
            raise ValueError(self.NOT_A_SIZE.format(slot=slot, size=size))
        if not self.SMALLEST <= percent <= self.BIGGEST:
            raise ValueError(self.NOT_A_SIZE.format(slot=slot, size=size))
        return percent

    def _number_of(self, slot: str, number: object) -> int:
        if slot != self.SIZED_SLOT:
            raise ValueError(self.NOT_NUMBERED.format(slot=slot))
        # True is a whole number to Python, and isn't one here.
        if not isinstance(number, int) or isinstance(number, bool):
            raise ValueError(self.NOT_A_NUMBER.format(slot=slot))
        if not 0 <= number <= self.HIGHEST_NUMBER:
            raise ValueError(self.NOT_A_NUMBER.format(slot=slot))
        return number
