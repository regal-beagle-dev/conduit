from collections.abc import Iterable
from typing import Any

from conduit.core.api.schemas import ErrorSchemaOutbound


class RouteResponses:
    @staticmethod
    def of(status: int, body: Any, *, errors: Iterable[int]) -> dict[int, Any]:
        return {status: body, **dict.fromkeys(errors, ErrorSchemaOutbound)}
