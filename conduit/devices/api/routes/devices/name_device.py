from django.http import HttpRequest

from conduit.devices.api.routes.devices.router import router
from conduit.devices.api.schemas import DeviceSchemaInbound, DeviceSchemaOutbound
from conduit.devices.models import Device
from conduit.devices.services import GroupDevices


@router.patch("/devices/{device_id}", response=DeviceSchemaOutbound)
def name_device(
    request: HttpRequest, device_id: str, payload: DeviceSchemaInbound
) -> Device:
    device = GroupDevices(request.auth.group_id).find(device_id)
    device.rename(payload.name)
    return device
