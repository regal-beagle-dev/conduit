from django.http import HttpRequest, HttpResponse
from ninja import Router, Status

from conduit.groups.auth import DeviceAuth
from conduit.groups.cookies import DeviceCookie
from conduit.groups.services import DeviceRegistry

router = Router(auth=DeviceAuth())


@router.put("/devices/{device_id}", response={204: None}, auth=None)
def join_device(
    request: HttpRequest, response: HttpResponse, device_id: str
) -> Status[None]:
    device = DeviceRegistry().join(device_id)
    DeviceCookie.for_device(device.id).set_on(response)
    return Status(204, None)
