from datetime import UTC, datetime, timedelta

import pytest
from django.utils import timezone

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.services import SessionRecorder
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestSessionRecorder:
    LAST_WEEK = datetime(2026, 12, 10, 18, 29, 40, 250_000, tzinfo=UTC)

    @pytest.fixture
    def session_id(self) -> str:
        return PrefixedId.generate(IdPrefix.SESSION)

    @pytest.fixture
    def recorder(self, group: Group) -> SessionRecorder:
        return SessionRecorder(group.id)

    @staticmethod
    def assert_taken(refusal: pytest.ExceptionInfo[ApiError]) -> None:
        assert (refusal.value.status, refusal.value.message) == (
            422,
            SessionRecorder.TAKEN,
        )

    def test_records_one_player_on_one_device_from_when_they_started(
        self, recorder: SessionRecorder, session_id: str, device: Device, player: Player
    ) -> None:
        session = recorder.record(session_id, device.id, player.id, self.LAST_WEEK)

        assert Session.objects.get() == session
        assert (session.id, session.device, session.player, session.started_at) == (
            session_id,
            device,
            player,
            self.LAST_WEEK,
        )

    def test_a_start_in_the_future_is_recorded_as_now(
        self, recorder: SessionRecorder, session_id: str, device: Device, player: Player
    ) -> None:
        next_year = timezone.now() + timedelta(days=365)

        session = recorder.record(session_id, device.id, player.id, next_year)

        assert abs(timezone.now() - session.started_at) < timedelta(seconds=5)

    def test_the_same_session_sent_again_changes_nothing(
        self, recorder: SessionRecorder, session_id: str, device: Device, player: Player
    ) -> None:
        recorder.record(session_id, device.id, player.id, self.LAST_WEEK)

        again = recorder.record(
            session_id, device.id, player.id, self.LAST_WEEK + timedelta(seconds=1)
        )

        assert Session.objects.count() == 1
        assert again.started_at == self.LAST_WEEK

    def test_refuses_a_session_that_names_a_different_player(
        self,
        recorder: SessionRecorder,
        session_id: str,
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")
        recorder.record(session_id, device.id, player.id, self.LAST_WEEK)

        with pytest.raises(ApiError) as refusal:
            recorder.record(session_id, device.id, nova.id, self.LAST_WEEK)

        self.assert_taken(refusal)
        assert Session.objects.get().player == player

    def test_refuses_a_session_that_names_a_different_device(
        self,
        recorder: SessionRecorder,
        session_id: str,
        device: Device,
        player: Player,
        group: Group,
    ) -> None:
        laptop = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )
        recorder.record(session_id, device.id, player.id, self.LAST_WEEK)

        with pytest.raises(ApiError) as refusal:
            recorder.record(session_id, laptop.id, player.id, self.LAST_WEEK)

        self.assert_taken(refusal)
        assert Session.objects.get().device == device

    def test_a_device_in_another_group_is_no_such_thing(
        self, recorder: SessionRecorder, session_id: str, player: Player
    ) -> None:
        their_device = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=Group.objects.create()
        )

        with pytest.raises(ApiError) as refusal:
            recorder.record(session_id, their_device.id, player.id, self.LAST_WEEK)

        assert refusal.value.status == 404
        assert not Session.objects.exists()

    def test_a_player_in_another_group_is_no_such_thing(
        self, recorder: SessionRecorder, session_id: str, device: Device
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        with pytest.raises(ApiError) as refusal:
            recorder.record(session_id, device.id, outsider.id, self.LAST_WEEK)

        assert refusal.value.status == 404
        assert not Session.objects.exists()

    def test_refuses_ids_of_the_wrong_kind(
        self, recorder: SessionRecorder, session_id: str, device: Device, player: Player
    ) -> None:
        with pytest.raises(InvalidId):
            recorder.record(player.id, device.id, player.id, self.LAST_WEEK)
        with pytest.raises(InvalidId):
            recorder.record(session_id, player.id, player.id, self.LAST_WEEK)
        with pytest.raises(InvalidId):
            recorder.record(session_id, device.id, device.id, self.LAST_WEEK)

        assert not Session.objects.exists()
