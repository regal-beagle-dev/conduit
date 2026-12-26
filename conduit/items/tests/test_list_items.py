from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.groups.models import Group
from conduit.items.models import Gift
from conduit.players.models import Player
from conduit.runs.models import Run
from conduit.users.models import User


@pytest.mark.django_db
class TestListItems:
    WON_AT = datetime(2026, 12, 27, 19, 2, 11, tzinfo=UTC)
    GIVEN_AT = datetime(2026, 12, 28, 15, 30, 0, tzinfo=UTC)

    @staticmethod
    def path_for(player_id: str) -> str:
        return f"/api/v1/players/{player_id}/items"

    @classmethod
    def won(cls, session: Session, item: str, game: str = "tic-tac-toe") -> Event:
        run = Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.1.0",
            started_at=cls.WON_AT,
        )
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=1,
            at=cls.WON_AT,
            type="award",
            data={"item": item},
        )

    @classmethod
    def given(cls, player: Player, admin: User, item: str, note: str) -> Gift:
        gift = Gift.objects.create(player=player, item=item, note=note, given_by=admin)
        Gift.objects.filter(pk=gift.pk).update(created_at=cls.GIVEN_AT)
        return gift

    def test_lists_what_a_player_has_in_the_contracts_shape(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        admin_user: User,
    ) -> None:
        self.won(session, "head.party-hat")
        self.given(
            session.player,
            admin_user,
            "hand.laser-sword",
            "For a whole week of made beds",
        )

        response = as_device(device).get(self.path_for(session.player_id))

        assert response.status_code == 200
        assert response.json() == {
            "items": [
                {
                    "item": "head.party-hat",
                    "at": "2026-12-27T19:02:11Z",
                    "how": "won",
                    "game": "tic-tac-toe",
                    "note": None,
                    "cost": None,
                },
                {
                    "item": "hand.laser-sword",
                    "at": "2026-12-28T15:30:00Z",
                    "how": "given",
                    "game": None,
                    "note": "For a whole week of made beds",
                    "cost": None,
                },
            ]
        }

    def test_a_player_with_nothing_gets_an_empty_list(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).get(self.path_for(player.id))

        assert response.status_code == 200
        assert response.json() == {"items": []}

    def test_any_device_in_the_group_can_see_what_any_player_has(
        self, as_device: Callable[[Device], Client], group: Group, session: Session
    ) -> None:
        self.won(session, "head.party-hat")
        another_computer = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )

        response = as_device(another_computer).get(self.path_for(session.player_id))

        assert [each["item"] for each in response.json()["items"]] == ["head.party-hat"]

    def test_lists_only_the_player_asked_about(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.won(session, "head.party-hat")
        sibling = Player.objects.create(group=session.player.group, nickname="Vega")

        assert as_device(device).get(self.path_for(sibling.id)).json() == {"items": []}

    def test_another_groups_player_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        assert as_device(device).get(self.path_for(outsider.id)).status_code == 404

    def test_a_player_that_doesnt_exist_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        nobody = PrefixedId.generate(IdPrefix.PLAYER)

        assert as_device(device).get(self.path_for(nobody)).status_code == 404

    def test_an_id_that_isnt_a_players_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        assert as_device(device).get(self.path_for(device.id)).status_code == 422

    def test_reading_needs_a_device_that_has_joined(
        self, client: Client, player: Player
    ) -> None:
        assert client.get(self.path_for(player.id)).status_code == 401

    def test_the_list_can_only_be_read(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).post(
            self.path_for(player.id), data={}, content_type="application/json"
        )

        assert response.status_code == 405
