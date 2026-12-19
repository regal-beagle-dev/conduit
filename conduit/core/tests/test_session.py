import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.players.models import Player


@pytest.mark.django_db
class TestSession:
    @pytest.fixture
    def session(self, device: Device, player: Player) -> Session:
        return Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=device,
            player=player,
            started_at=timezone.now(),
        )

    def test_is_one_player_on_one_device(
        self, session: Session, device: Device, player: Player
    ) -> None:
        assert list(device.sessions.all()) == [session]
        assert list(player.sessions.all()) == [session]

    def test_is_not_given_an_id_by_the_api(self) -> None:
        assert Session().id == ""

    def test_the_database_refuses_an_id_of_another_kind(
        self, device: Device, player: Player
    ) -> None:
        with (
            pytest.raises(IntegrityError, match="core_session_id_is_ses"),
            transaction.atomic(),
        ):
            Session.objects.create(
                id=PrefixedId.generate(IdPrefix.RUN),
                device=device,
                player=player,
                started_at=timezone.now(),
            )

    def test_keeps_its_player_and_device_from_being_deleted(
        self, session: Session, device: Device, player: Player
    ) -> None:
        with pytest.raises(ProtectedError):
            player.delete()
        with pytest.raises(ProtectedError):
            device.delete()
