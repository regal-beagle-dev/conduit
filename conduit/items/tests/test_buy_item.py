from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.groups.models import Group
from conduit.items.api.schemas import PurchaseSchemaInbound
from conduit.items.models import Purchase
from conduit.items.services import PlayerShop
from conduit.players.models import Player
from conduit.runs.models import Run


@pytest.mark.django_db
class TestBuyItem:
    @staticmethod
    def path_for(player_id: str, item: str = "head.wizard-hat") -> str:
        return f"/api/v1/players/{player_id}/items/{item}"

    @staticmethod
    def buy(browser: Client, path: str, body: object) -> object:
        return browser.put(path, data=body, content_type="application/json")

    @staticmethod
    def earned(session: Session, points: int) -> None:
        run = Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game="catch-the-answer",
            version="v1.1.0",
            started_at=datetime(2026, 12, 27, 18, 30, tzinfo=UTC),
        )
        for seq in range(1, points // 5 + 1):
            Event.objects.create(
                id=PrefixedId.generate(IdPrefix.EVENT),
                run=run,
                seq=seq,
                at=run.started_at,
                type="points",
                data={"points": 5},
            )

    def test_buying_is_200_and_the_item_as_it_is_listed(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.earned(session, 120)
        browser = as_device(device)

        response = self.buy(browser, self.path_for(session.player_id), {"cost": 100})

        assert response.status_code == 200
        bought = response.json()
        assert bought.pop("at").endswith("Z")
        assert bought == {
            "item": "head.wizard-hat",
            "how": "bought",
            "game": None,
            "note": None,
            "cost": 100,
        }
        listed = browser.get(f"/api/v1/players/{session.player_id}/items").json()
        assert [each["item"] for each in listed["items"]] == ["head.wizard-hat"]

    def test_the_player_comes_back_with_the_points_they_have_left(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.earned(session, 120)
        browser = as_device(device)

        self.buy(browser, self.path_for(session.player_id), {"cost": 100})

        players = browser.get("/api/v1/players").json()["players"]
        assert [each["points"] for each in players] == [20]

    def test_without_enough_points_it_is_422_and_says_how_many_they_have(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.earned(session, 40)

        response = self.buy(
            as_device(device), self.path_for(session.player_id), {"cost": 100}
        )

        assert response.status_code == 422
        assert response.json() == {"error": "Comet has 40 points, and this costs 100"}
        assert not Purchase.objects.exists()

    def test_buying_twice_is_safe_and_costs_once(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.earned(session, 120)
        browser = as_device(device)
        path = self.path_for(session.player_id)

        first = self.buy(browser, path, {"cost": 100})
        again = self.buy(browser, path, {"cost": 100})

        assert again.status_code == 200
        assert again.json() == first.json()
        assert Purchase.objects.count() == 1

    @pytest.mark.parametrize(
        "body", [{}, {"cost": 0}, {"cost": "100"}, {"cost": 10_001}, {"cost": None}]
    )
    def test_a_cost_that_isnt_one_is_422_and_says_why(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        body: dict[str, object],
    ) -> None:
        self.earned(session, 120)

        response = self.buy(as_device(device), self.path_for(session.player_id), body)

        assert response.status_code == 422
        expected = (
            PurchaseSchemaInbound.NOT_A_COST if "cost" in body else "cost is missing"
        )
        assert response.json() == {"error": expected}
        assert not Purchase.objects.exists()

    def test_an_item_that_isnt_shaped_like_one_is_422(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.earned(session, 120)

        response = self.buy(
            as_device(device),
            self.path_for(session.player_id, "Wizard-Hat"),
            {"cost": 100},
        )

        assert response.status_code == 422
        assert response.json() == {"error": PlayerShop.NOT_AN_ITEM}

    def test_any_device_in_the_group_can_buy_for_any_player(
        self, as_device: Callable[[Device], Client], group: Group, session: Session
    ) -> None:
        self.earned(session, 120)
        another_computer = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )

        response = self.buy(
            as_device(another_computer),
            self.path_for(session.player_id),
            {"cost": 100},
        )

        assert response.status_code == 200

    def test_another_groups_player_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        response = self.buy(
            as_device(device), self.path_for(outsider.id), {"cost": 100}
        )

        assert response.status_code == 404

    def test_buying_needs_a_device_that_has_joined(
        self, lobby: Client, player: Player
    ) -> None:
        response = self.buy(lobby, self.path_for(player.id), {"cost": 100})

        assert response.status_code == 401

    def test_a_purchase_from_another_site_is_refused(
        self, client: Client, player: Player
    ) -> None:
        response = self.buy(client, self.path_for(player.id), {"cost": 100})

        assert response.status_code == 403
