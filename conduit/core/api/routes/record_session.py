from django.http import HttpRequest
from ninja import Path, Status

from conduit.core.api import RouteResponses
from conduit.core.api.routes.router import router
from conduit.core.api.schemas import SessionSchemaInbound
from conduit.core.services import SessionRecorder


@router.put(
    "/sessions/{session_id}",
    tags=["Sessions"],
    summary="Record a session: one player on one device",
    response=RouteResponses.of(204, None, errors=[401, 403, 404, 422]),
)
def record_session(
    request: HttpRequest,
    payload: SessionSchemaInbound,
    session_id: str = Path(..., description="The id the device made for the session"),
) -> Status[None]:
    recorder = SessionRecorder(request.auth.group_id)
    recorder.record(session_id, payload.device, payload.player, payload.startedAt)
    return Status(204, None)
