import secrets
import string


class DeviceMadeId:
    ALPHABET = string.digits + string.ascii_letters
    RANDOM_LENGTH = 24

    @classmethod
    def new(cls, prefix: str) -> str:
        random_part = "".join(
            secrets.choice(cls.ALPHABET) for _ in range(cls.RANDOM_LENGTH)
        )
        return f"{prefix}_{random_part}"
