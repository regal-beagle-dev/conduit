from django.contrib.admin.utils import quote
from django.test import Client

from conduit.devices.admin import DeviceAdmin
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


class TestDeviceAdmin:
    LIST = "/admin/devices/device/"

    @staticmethod
    def change(device: Device) -> str:
        return f"/admin/devices/device/{quote(device.id)}/change/"

    def test_lists_each_device_with_who_is_playing_on_it(
        self, signed_in: Client, device: Device, player: Player
    ) -> None:
        Device.objects.filter(pk=device.pk).update(
            name="Kitchen laptop", current_player=player
        )

        page = signed_in.get(self.LIST).content.decode()

        assert "Kitchen laptop" in page
        assert device.id in page
        assert "Comet" in page

    def test_a_device_nobody_named_says_so(
        self, signed_in: Client, device: Device
    ) -> None:
        assert DeviceAdmin.NOT_NAMED in signed_in.get(self.LIST).content.decode()

    def test_an_admin_names_a_device(self, signed_in: Client, device: Device) -> None:
        response = signed_in.post(self.change(device), {"name": "Kitchen laptop"})

        assert response.status_code == 302
        device.refresh_from_db()
        assert device.name == "Kitchen laptop"

    def test_a_name_longer_than_the_api_allows_is_refused(
        self, signed_in: Client, device: Device
    ) -> None:
        too_long = "x" * (Device.NAME_MAX_LENGTH + 1)

        response = signed_in.post(self.change(device), {"name": too_long})

        assert response.status_code == 200
        device.refresh_from_db()
        assert device.name == ""

    def test_only_the_name_can_be_changed(
        self, signed_in: Client, device: Device, player: Player
    ) -> None:
        seen = device.last_seen_at

        signed_in.post(
            self.change(device),
            {
                "name": "Kitchen laptop",
                "current_player": player.id,
                "last_seen_at_0": "2020-01-01",
                "last_seen_at_1": "00:00:00",
            },
        )

        device.refresh_from_db()
        assert (device.current_player, device.last_seen_at) == (None, seen)

    def test_a_device_whose_id_looks_like_one_of_djangos_escapes_still_opens(
        self, signed_in: Client, group: Group
    ) -> None:
        tricky = Device.objects.create(id="dev_5C" + "y" * 22, group=group)
        its_page = self.change(tricky)

        listed = signed_in.get(self.LIST).content.decode()

        assert (
            its_page == "/admin/devices/device/dev_5F5Cyyyyyyyyyyyyyyyyyyyyyy/change/"
        )
        assert its_page in listed
        assert tricky.id in signed_in.get(its_page).content.decode()

    def test_a_device_cant_be_added_by_hand(self, signed_in: Client, db: None) -> None:
        assert signed_in.get("/admin/devices/device/add/").status_code == 403

    def test_a_device_cant_be_deleted(self, signed_in: Client, device: Device) -> None:
        response = signed_in.post(
            f"/admin/devices/device/{quote(device.id)}/delete/", {"post": "yes"}
        )

        assert response.status_code == 403
        assert Device.objects.filter(pk=device.pk).exists()
