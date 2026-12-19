from typing import Any

from ninja import Schema


class BasePlayerSchema(Schema):
    nickname: str
    avatar: dict[str, Any]
