from django.http import HttpRequest
from ninja import Path

from conduit.core.api import RouteResponses
from conduit.events.api.routes.router import router
from conduit.events.api.schemas import (
    EventBatchSchemaInbound,
    EventReceiptSchemaOutbound,
)
from conduit.events.services import EventIntake, IntakeReceipt


@router.post(
    "/runs/{run_id}/events",
    summary="Record up to 100 things that happened during a run",
    response=RouteResponses.of(
        200, EventReceiptSchemaOutbound, errors=[401, 403, 404, 413, 422]
    ),
)
def record_events(
    request: HttpRequest,
    payload: EventBatchSchemaInbound,
    run_id: str = Path(..., description="The run the events belong to"),
) -> IntakeReceipt:
    return EventIntake(request.auth.group_id).take(run_id, payload.events)
