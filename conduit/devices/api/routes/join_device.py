from django.http import HttpRequest, HttpResponse
from ninja import Path, Status

from conduit.core.api import RouteResponses
from conduit.devices.api.routes.router import router
from conduit.devices.cookies import DeviceCookie
from conduit.devices.services import DeviceRegistry


@router.put(
    "/devices/{device_id}",
    auth=None,
    summary="Add this device to the group and hand back its cookie",
    response=RouteResponses.of(204, None, errors=[403, 404, 422]),
)
def join_device(
    request: HttpRequest,
    response: HttpResponse,
    device_id: str = Path(..., description="The id this device made for itself"),
) -> Status[None]:
    device = DeviceRegistry().join(device_id)
    DeviceCookie.for_device(device.id).set_on(response)
    return Status(204, None)
