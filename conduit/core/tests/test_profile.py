from datetime import timedelta

import pytest
from django.utils import timezone

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.services import Profile, SessionRecorder
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestProfile:
    @pytest.fixture
    def session_id(self) -> str:
        return PrefixedId.generate(IdPrefix.SESSION)

    @pytest.fixture
    def nova(self, group: Group) -> Player:
        return Player.objects.create(group=group, nickname="Nova")

    def test_nobody_is_playing_on_a_device_at_first(self, device: Device) -> None:
        with pytest.raises(ApiError) as refusal:
            Profile(device).player()

        assert refusal.value.status == 401
        assert refusal.value.message == Profile.NOBODY_PLAYING

    def test_starting_makes_the_player_who_is_playing(
        self, device: Device, player: Player, session_id: str
    ) -> None:
        started = Profile(device).start_playing(player.id, session_id)

        device.refresh_from_db()
        assert started == player
        assert device.current_player == player
        assert Profile(device).player() == player

    def test_starting_records_a_session_that_began_when_the_call_arrived(
        self, device: Device, player: Player, session_id: str
    ) -> None:
        Profile(device).start_playing(player.id, session_id)

        session = Session.objects.get()
        assert (session.id, session.device, session.player) == (
            session_id,
            device,
            player,
        )
        assert timezone.now() - session.started_at < timedelta(seconds=5)

    def test_starting_again_with_the_same_session_changes_nothing(
        self, device: Device, player: Player, session_id: str
    ) -> None:
        Profile(device).start_playing(player.id, session_id)
        long_ago = timezone.now() - timedelta(days=3)
        Session.objects.update(started_at=long_ago)

        Profile(device).start_playing(player.id, session_id)

        assert Session.objects.get().started_at == long_ago

    def test_every_new_pick_is_a_new_session(
        self, device: Device, player: Player, nova: Player, session_id: str
    ) -> None:
        Profile(device).start_playing(player.id, session_id)

        Profile(device).start_playing(nova.id, PrefixedId.generate(IdPrefix.SESSION))

        device.refresh_from_db()
        assert device.current_player == nova
        assert Session.objects.count() == 2

    def test_refuses_a_session_another_player_used(
        self, device: Device, player: Player, nova: Player, session_id: str
    ) -> None:
        Profile(device).start_playing(player.id, session_id)

        with pytest.raises(ApiError) as refusal:
            Profile(device).start_playing(nova.id, session_id)

        device.refresh_from_db()
        assert (refusal.value.status, refusal.value.message) == (
            422,
            SessionRecorder.TAKEN,
        )
        assert device.current_player == player
        assert Session.objects.get().player == player

    def test_refuses_a_session_another_device_used(
        self, device: Device, player: Player, group: Group, session_id: str
    ) -> None:
        laptop = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )
        Profile(laptop).start_playing(player.id, session_id)

        with pytest.raises(ApiError) as refusal:
            Profile(device).start_playing(player.id, session_id)

        device.refresh_from_db()
        assert refusal.value.status == 422
        assert device.current_player is None

    def test_another_groups_player_is_no_such_thing(
        self, device: Device, session_id: str
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        with pytest.raises(ApiError) as refusal:
            Profile(device).start_playing(outsider.id, session_id)

        assert refusal.value.status == 404
        assert not Session.objects.exists()

    def test_refuses_ids_of_the_wrong_kind(
        self, device: Device, player: Player, session_id: str
    ) -> None:
        with pytest.raises(InvalidId):
            Profile(device).start_playing(session_id, session_id)
        with pytest.raises(InvalidId):
            Profile(device).start_playing(player.id, player.id)

        assert not Session.objects.exists()

    def test_stopping_leaves_nobody_playing_and_keeps_the_session(
        self, device: Device, player: Player, session_id: str
    ) -> None:
        Profile(device).start_playing(player.id, session_id)

        Profile(device).stop_playing()

        device.refresh_from_db()
        assert device.current_player is None
        assert Session.objects.count() == 1

    def test_stopping_when_nobody_is_playing_changes_nothing(
        self, device: Device
    ) -> None:
        Profile(device).stop_playing()

        device.refresh_from_db()
        assert device.current_player is None
