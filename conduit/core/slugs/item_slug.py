import re


class ItemSlug:
    MAX_LENGTH = 40
    PATTERN = "^[a-z]+\\.[a-z0-9-]+$"
    EXAMPLE = "head.wizard-hat"

    _SHAPE = re.compile(r"([a-z]+)\.[a-z0-9-]+")

    @classmethod
    def is_valid(cls, value: object) -> bool:
        return cls.slot_of(value) is not None

    @classmethod
    def slot_of(cls, value: object) -> str | None:
        if not isinstance(value, str) or len(value) > cls.MAX_LENGTH:
            return None
        shaped = cls._SHAPE.fullmatch(value)
        return shaped.group(1) if shaped else None
