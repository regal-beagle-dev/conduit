from django.db.models import QuerySet
from django.http import HttpRequest

from conduit.devices.api.routes.devices.router import router
from conduit.devices.api.schemas import DeviceListSchemaOutbound
from conduit.devices.models import Device
from conduit.devices.services import GroupDevices


@router.get("/devices", response=DeviceListSchemaOutbound)
def list_devices(request: HttpRequest) -> dict[str, QuerySet[Device]]:
    return {"devices": GroupDevices(request.auth.group_id).all()}
