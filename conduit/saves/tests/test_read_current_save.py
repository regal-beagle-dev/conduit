from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.slugs import GameSlug
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.saves.models import Save
from conduit.saves.services import SaveKeeper


@pytest.mark.django_db
class TestReadCurrentSave:
    TEN_TO_SEVEN = datetime(2026, 12, 17, 18, 40, 0, tzinfo=UTC)

    @staticmethod
    def path_for(player_id: str, game: str = "tic-tac-toe") -> str:
        return f"/api/v1/players/{player_id}/games/{game}/saves/current"

    @staticmethod
    def saved(session: Session, data: object, at: datetime, **fields: object) -> Save:
        return Save.objects.create(
            **{
                "id": PrefixedId.generate(IdPrefix.SAVE),
                "player": session.player,
                "game": "tic-tac-toe",
                "session": session,
                "saved_at": at,
                "data": data,
                **fields,
            }
        )

    def test_reading_returns_the_newest_save_in_the_contracts_shape(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.saved(session, {"chapter": "gate"}, self.TEN_TO_SEVEN - timedelta(days=1))
        newest = self.saved(session, {"chapter": "bridge"}, self.TEN_TO_SEVEN)

        response = as_device(device).get(self.path_for(session.player_id))

        assert response.status_code == 200
        assert response.json() == {
            "id": newest.id,
            "session": session.id,
            "savedAt": "2026-12-17T18:40:00Z",
            "data": {"chapter": "bridge"},
        }

    def test_reading_a_save_that_is_json_null_returns_null_data(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.saved(session, None, self.TEN_TO_SEVEN)

        response = as_device(device).get(self.path_for(session.player_id))

        assert response.status_code == 200
        assert response.json()["data"] is None

    def test_reading_returns_only_that_games_save(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.saved(session, {"wins": 3}, self.TEN_TO_SEVEN)
        self.saved(
            session, {"chapter": "bridge"}, self.TEN_TO_SEVEN, game="escape-moria"
        )

        response = as_device(device).get(
            self.path_for(session.player_id, "escape-moria")
        )

        assert response.json()["data"] == {"chapter": "bridge"}

    def test_any_device_in_the_group_can_read_any_players_save(
        self,
        as_device: Callable[[Device], Client],
        group: Group,
        session: Session,
    ) -> None:
        self.saved(session, {"chapter": "bridge"}, self.TEN_TO_SEVEN)
        another_computer = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )

        response = as_device(another_computer).get(self.path_for(session.player_id))

        assert response.status_code == 200

    def test_no_save_yet_is_404(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).get(self.path_for(player.id))

        assert response.status_code == 404
        assert response.json() == {"error": SaveKeeper.NONE_YET}

    def test_another_groups_player_is_404(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        outsider = Player.objects.create(group=Group.objects.create(), nickname="Vega")

        assert as_device(device).get(self.path_for(outsider.id)).status_code == 404

    def test_a_game_that_isnt_named_like_a_folder_is_422(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).get(self.path_for(player.id, "Tic_Tac_Toe"))

        assert response.status_code == 422
        assert response.json() == {"error": GameSlug.NOT_A_SLUG}

    def test_reading_needs_a_device_that_has_joined(
        self, client: Client, player: Player
    ) -> None:
        assert client.get(self.path_for(player.id)).status_code == 401

    def test_the_word_current_is_not_taken_for_a_save_id(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        response = as_device(device).put(
            self.path_for(session.player_id),
            data={"session": session.id, "savedAt": "2026-12-17T18:40:00Z", "data": 1},
            content_type="application/json",
        )

        assert response.status_code == 405
        assert not Save.objects.exists()
