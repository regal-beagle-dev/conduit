import re
import secrets
import string

from conduit.core.ids.id_prefix import IdPrefix


class PrefixedId:
    ALPHABET = string.digits + string.ascii_uppercase + string.ascii_lowercase
    RANDOM_LENGTH = 24
    LENGTH = len("plr_") + RANDOM_LENGTH

    # Only ever used with fullmatch: "$" would accept a trailing newline.
    _SHAPE = re.compile(rf"[a-z]{{3}}_[0-9A-Za-z]{{{RANDOM_LENGTH}}}")

    @classmethod
    def generate(cls, prefix: IdPrefix | str) -> str:
        random_part = "".join(
            secrets.choice(cls.ALPHABET) for _ in range(cls.RANDOM_LENGTH)
        )
        return f"{IdPrefix(prefix)}_{random_part}"

    @classmethod
    def is_valid(cls, value: object, prefix: IdPrefix | str | None = None) -> bool:
        if not isinstance(value, str) or cls._SHAPE.fullmatch(value) is None:
            return False
        return prefix is None or value.startswith(f"{IdPrefix(prefix)}_")

    @classmethod
    def database_pattern(cls, prefix: IdPrefix | str) -> str:
        return rf"^{IdPrefix(prefix)}_[0-9A-Za-z]{{{cls.RANDOM_LENGTH}}}$"
