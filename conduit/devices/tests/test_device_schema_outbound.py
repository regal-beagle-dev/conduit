from datetime import UTC, datetime

import pytest

from conduit.devices.api.schemas import DeviceSchemaOutbound
from conduit.devices.models import Device


@pytest.mark.django_db
class TestDeviceSchemaOutbound:
    def test_is_an_id_a_name_and_when_it_was_last_seen(self, device: Device) -> None:
        device.name = "kitchen laptop"
        device.last_seen_at = datetime(2026, 12, 17, 18, 30, 0, 250000, tzinfo=UTC)

        assert DeviceSchemaOutbound.from_orm(device).model_dump() == {
            "id": device.id,
            "name": "kitchen laptop",
            "lastSeenAt": "2026-12-17T18:30:00Z",
        }

    def test_has_no_name_until_the_device_is_named(self, device: Device) -> None:
        assert DeviceSchemaOutbound.from_orm(device).name is None
