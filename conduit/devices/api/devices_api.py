from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse
from ninja import Router, Status

from conduit.devices.api.schemas import (
    DeviceListSchemaOutbound,
    DeviceSchemaInbound,
    DeviceSchemaOutbound,
)
from conduit.devices.auth import DeviceAuth
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.devices.services import DeviceRegistry, GroupDevices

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
    return {"devices": GroupDevices(request.auth.group_id).all()}


@router.patch("/devices/{device_id}", response=DeviceSchemaOutbound)
def name_device(
    request: HttpRequest, device_id: str, payload: DeviceSchemaInbound
) -> Device:
    device = GroupDevices(request.auth.group_id).find(device_id)
    device.rename(payload.name)
    return device
