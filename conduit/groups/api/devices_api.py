from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse
from ninja import Router, Status

from conduit.groups.api.schemas import (
    DeviceListSchemaOutbound,
    DeviceSchemaInbound,
    DeviceSchemaOutbound,
)
from conduit.groups.auth import DeviceAuth
from conduit.groups.cookies import DeviceCookie
from conduit.groups.models import Device
from conduit.groups.services import DeviceRegistry, GroupScope

router = Router(auth=DeviceAuth())


@router.put("/devices/{device_id}", response={204: None}, auth=None)
def join_device(
    request: HttpRequest, response: HttpResponse, device_id: str
) -> Status[None]:
    device = DeviceRegistry().join(device_id)
    DeviceCookie.for_device(device.id).set_on(response)
    return Status(204, None)


@router.get("/devices", response=DeviceListSchemaOutbound)
def list_devices(request: HttpRequest) -> dict[str, QuerySet[Device]]:
    return {"devices": GroupScope(request.auth.group_id).devices()}


@router.patch("/devices/{device_id}", response=DeviceSchemaOutbound)
def name_device(
    request: HttpRequest, device_id: str, payload: DeviceSchemaInbound
) -> Device:
    device = GroupScope(request.auth.group_id).device(device_id)
    device.rename(payload.name)
    return device
