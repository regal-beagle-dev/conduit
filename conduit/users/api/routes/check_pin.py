from django.http import HttpRequest

from conduit.core.api import RouteResponses
from conduit.users.api.routes.router import router
from conduit.users.api.schemas import PinSchemaInbound, PinSchemaOutbound
from conduit.users.models import User
from conduit.users.services import PinHolders


@router.post(
    "/pin",
    summary="Say whose PIN this is, before showing the settings for grown-ups",
    response=RouteResponses.of(200, PinSchemaOutbound, errors=[401, 403, 422, 429]),
)
def check_pin(request: HttpRequest, payload: PinSchemaInbound) -> User:
    return PinHolders().holder_of(payload.pin)
