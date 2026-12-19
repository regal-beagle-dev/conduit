from ninja import NinjaAPI
from ninja.operation import Operation

from conduit.core.errors import ErrorHandlers


class ArcadeApi(NinjaAPI):
    TITLE = "conduit"
    VERSION = "1"
    DESCRIPTION = (
        "The arcade's API: players, sessions, saves and results. This page is "
        "generated from the running code, so it says what the API does. The "
        "contract, docs/api.md in the arcade repository, says what it should do."
    )

    def __init__(self) -> None:
        super().__init__(
            title=self.TITLE, version=self.VERSION, description=self.DESCRIPTION
        )
        ErrorHandlers(self).install()

    def get_openapi_operation_id(self, operation: Operation) -> str:
        return operation.view_func.__name__
