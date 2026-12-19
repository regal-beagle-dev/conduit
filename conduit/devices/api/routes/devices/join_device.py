from django.http import HttpRequest, HttpResponse
from ninja import Status

from conduit.devices.api.routes.devices.router import router
from conduit.devices.cookies import DeviceCookie
from conduit.devices.services import DeviceRegistry


@router.put("/devices/{device_id}", response={204: None}, auth=None)
def join_device(
    request: HttpRequest, response: HttpResponse, device_id: str
) -> Status[None]:
    device = DeviceRegistry().join(device_id)
    DeviceCookie.for_device(device.id).set_on(response)
    return Status(204, None)
