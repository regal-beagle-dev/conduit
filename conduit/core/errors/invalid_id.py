from conduit.core.errors.api_error import ApiError
from conduit.core.ids import IdPrefix, PrefixedId


class InvalidId(ApiError):
    def __init__(self, value: object, prefix: IdPrefix) -> None:
        super().__init__(422, f"“{value}” is not a {prefix.name.lower()} id")

    @classmethod
    def raise_unless_valid(cls, value: object, prefix: IdPrefix) -> None:
        if not PrefixedId.is_valid(value, prefix):
            raise cls(value, prefix)
