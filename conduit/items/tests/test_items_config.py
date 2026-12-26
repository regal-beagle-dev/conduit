from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.points import PlayerPointsSource
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.items.models import Purchase
from conduit.runs.models import Run


@pytest.mark.django_db
class TestItemsConfig:
    @staticmethod
    def earned(session: Session, points: int) -> None:
        run = Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game="catch-the-answer",
            version="v1.1.0",
            started_at=datetime(2026, 12, 27, 18, 30, tzinfo=UTC),
        )
        Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=1,
            at=run.started_at,
            type="points",
            data={"points": points},
        )

    def test_tells_the_rest_of_conduit_how_many_points_a_player_has_left(
        self, session: Session
    ) -> None:
        self.earned(session, 40)
        Purchase.objects.create(player=session.player, item="head.cap", cost=20)

        assert PlayerPointsSource.left_for(session.player) == 20

    def test_so_a_player_comes_back_with_their_points_wherever_they_come_back(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.earned(session, 40)
        device.current_player = session.player
        device.save()
        browser = as_device(device)

        listed = browser.get("/api/v1/players").json()["players"]
        profile = browser.get("/api/v1/profile").json()

        assert [each["points"] for each in listed] == [40]
        assert profile["points"] == 40
