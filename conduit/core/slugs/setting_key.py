import re


class SettingKey:
    MAX_LENGTH = 60
    PATTERN = "^[a-z0-9]+([.-][a-z0-9]+)*$"
    EXAMPLE = "points.win"

    _SHAPE = re.compile(r"[a-z0-9]+([.-][a-z0-9]+)*")

    @classmethod
    def is_valid(cls, value: object) -> bool:
        if not isinstance(value, str) or len(value) > cls.MAX_LENGTH:
            return False
        return cls._SHAPE.fullmatch(value) is not None
