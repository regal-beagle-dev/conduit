from ninja import Router

from conduit.devices.auth import DeviceAuth

router = Router(auth=DeviceAuth(), tags=["Who is playing"])
