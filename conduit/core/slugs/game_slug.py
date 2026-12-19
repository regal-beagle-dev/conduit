import re


class GameSlug:
    MAX_LENGTH = 63
    PATTERN = "^[a-z0-9-]+$"
    NOT_A_SLUG = (
        "game must be a game's folder name: lowercase letters, digits and hyphens"
    )

    _SHAPE = re.compile(r"[a-z0-9-]+")

    @classmethod
    def is_valid(cls, value: object) -> bool:
        if not isinstance(value, str) or len(value) > cls.MAX_LENGTH:
            return False
        return cls._SHAPE.fullmatch(value) is not None
