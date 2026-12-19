from django.db.models import QuerySet
from django.http import HttpRequest

from conduit.core.api import RouteResponses
from conduit.devices.api.routes.router import router
from conduit.devices.api.schemas import DeviceListSchemaOutbound
from conduit.devices.models import Device
from conduit.devices.services import GroupDevices


@router.get(
    "/devices",
    summary="List the group's devices, in the order they joined",
    response=RouteResponses.of(200, DeviceListSchemaOutbound, errors=[401]),
)
def list_devices(request: HttpRequest) -> dict[str, QuerySet[Device]]:
    return {"devices": GroupDevices(request.auth.group_id).all()}
