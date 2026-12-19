from django.http import HttpRequest
from ninja import Path, Status

from conduit.core.api import RouteResponses
from conduit.runs.api.routes.router import router
from conduit.runs.api.schemas import RunSchemaInbound
from conduit.runs.services import RunRecorder


@router.put(
    "/runs/{run_id}",
    summary="Record a run: one game played once, within a session",
    response=RouteResponses.of(204, None, errors=[401, 403, 404, 422]),
)
def record_run(
    request: HttpRequest,
    payload: RunSchemaInbound,
    run_id: str = Path(..., description="The id the device made for the run"),
) -> Status[None]:
    recorder = RunRecorder(request.auth.group_id)
    recorder.record(
        run_id, payload.session, payload.game, payload.version, payload.startedAt
    )
    return Status(204, None)
