from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestDevice:
    def test_is_not_given_an_id_by_the_api(self) -> None:
        assert Device().id == ""

    def test_starts_with_nobody_playing(self, device: Device) -> None:
        assert device.current_player is None

    def test_starts_without_a_name(self, device: Device) -> None:
        assert device.name == ""

    def test_is_called_by_its_name_once_it_has_one(self, device: Device) -> None:
        assert str(device) == device.id

        device.name = "kitchen laptop"

        assert str(device) == "kitchen laptop"

    def test_has_been_seen_as_soon_as_it_exists(self, device: Device) -> None:
        assert timezone.now() - device.last_seen_at < timedelta(seconds=5)

    def test_marking_it_seen_moves_only_when_it_was_last_seen(
        self, device: Device
    ) -> None:
        long_ago = timezone.now() - timedelta(days=30)
        Device.objects.filter(pk=device.pk).update(
            last_seen_at=long_ago, updated_at=long_ago
        )
        device.refresh_from_db()

        device.mark_seen()

        device.refresh_from_db()
        assert timezone.now() - device.last_seen_at < timedelta(seconds=5)
        assert device.updated_at == long_ago

    def test_cleaning_refuses_an_id_that_isnt_a_device_id(self, group: Group) -> None:
        device = Device(id=PrefixedId.generate(IdPrefix.PLAYER), group=group)

        with pytest.raises(ValidationError) as refusal:
            device.full_clean()

        assert refusal.value.error_dict["id"][0].code == "invalid_id"

    @pytest.mark.parametrize(
        "malformed",
        [
            "",
            "dev_short",
            "dev_2EPRDw3pe1X3GnxBfUpHgo3-",
            "dev_2EPRDw3pe1X3GnxBfUpHgo3\n",
        ],
    )
    def test_the_database_refuses_a_malformed_id_even_without_cleaning(
        self, group: Group, malformed: str
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="devices_device_id_is_dev"),
            transaction.atomic(),
        ):
            Device.objects.create(id=malformed, group=group)

    def test_the_database_refuses_an_id_of_another_kind(self, group: Group) -> None:
        player_id = PrefixedId.generate(IdPrefix.PLAYER)

        with (
            pytest.raises(IntegrityError, match="devices_device_id_is_dev"),
            transaction.atomic(),
        ):
            Device.objects.create(id=player_id, group=group)

    def test_keeps_whoever_is_playing_from_being_deleted(
        self, device: Device, player: Player
    ) -> None:
        device.current_player = player
        device.save()

        with pytest.raises(ProtectedError):
            player.delete()
