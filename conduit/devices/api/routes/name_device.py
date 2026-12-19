from django.http import HttpRequest
from ninja import Path

from conduit.core.api import RouteResponses
from conduit.devices.api.routes.router import router
from conduit.devices.api.schemas import DeviceSchemaInbound, DeviceSchemaOutbound
from conduit.devices.models import Device
from conduit.devices.services import GroupDevices


@router.patch(
    "/devices/{device_id}",
    summary="Name a device",
    response=RouteResponses.of(200, DeviceSchemaOutbound, errors=[401, 403, 404, 422]),
)
def name_device(
    request: HttpRequest,
    payload: DeviceSchemaInbound,
    device_id: str = Path(..., description="Any device in the group"),
) -> Device:
    device = GroupDevices(request.auth.group_id).find(device_id)
    device.rename(payload.name)
    return device
