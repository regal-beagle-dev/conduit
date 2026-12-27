from ninja import Schema
from pydantic import Field

from conduit.users.models import User


class PinSchemaOutbound(Schema):
    name: str = Field(
        description="The name the PIN's admin signs in with",
        examples=["first-admin"],
    )

    @staticmethod
    def resolve_name(user: User) -> str:
        return user.username
