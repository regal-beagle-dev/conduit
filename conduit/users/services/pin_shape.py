import re


class PinShape:
    EXAMPLE = "4071"
    NOT_A_PIN = "pin must be 4 to 8 digits"

    _SHAPE = re.compile(r"[0-9]{4,8}")

    @classmethod
    def is_valid(cls, value: object) -> bool:
        return isinstance(value, str) and cls._SHAPE.fullmatch(value) is not None

    @classmethod
    def checked(cls, value: object) -> str:
        if not cls.is_valid(value):
            raise ValueError(cls.NOT_A_PIN)
        return value
