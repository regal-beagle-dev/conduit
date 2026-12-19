from collections.abc import Callable
from typing import Any

import pytest
from django.conf import settings
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.slugs import GameSlug
from conduit.devices.cookies import DeviceCookie
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.saves.models import Save
from conduit.saves.services import SaveKeeper


@pytest.mark.django_db
class TestWriteSave:
    @staticmethod
    def new_id() -> str:
        return PrefixedId.generate(IdPrefix.SAVE)

    @staticmethod
    def path_for(player_id: str, save_id: str, game: str = "tic-tac-toe") -> str:
        return f"/api/v1/players/{player_id}/games/{game}/saves/{save_id}"

    @staticmethod
    def body_for(session: Session, **changes: Any) -> dict[str, Any]:
        return {
            "session": session.id,
            "savedAt": "2026-12-17T18:40:00Z",
            "data": {"chapter": "bridge"},
            **changes,
        }

    def write(
        self, browser: Client, session: Session, save_id: str, **changes: Any
    ) -> Any:
        return browser.put(
            self.path_for(session.player_id, save_id),
            data=self.body_for(session, **changes),
            content_type="application/json",
        )

    def test_writing_is_200_and_the_current_save_in_the_contracts_shape(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        save_id = self.new_id()

        response = self.write(as_device(device), session, save_id)

        assert response.status_code == 200
        assert response.json() == {
            "id": save_id,
            "session": session.id,
            "savedAt": "2026-12-17T18:40:00Z",
            "data": {"chapter": "bridge"},
        }
        assert Save.objects.get().player == session.player

    def test_an_old_save_sent_late_answers_with_the_newer_one(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        browser, newest = as_device(device), self.new_id()
        self.write(browser, session, newest)

        response = self.write(
            browser,
            session,
            self.new_id(),
            savedAt="2026-12-15T09:00:00Z",
            data={"chapter": "gate"},
        )

        assert response.status_code == 200
        assert response.json()["id"] == newest
        assert Save.objects.count() == 2

    def test_writing_keeps_the_fraction_of_a_second_the_device_sent(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        response = self.write(
            as_device(device),
            session,
            self.new_id(),
            savedAt="2026-12-17T18:40:00.250Z",
        )

        assert response.json()["savedAt"] == "2026-12-17T18:40:00.250Z"

    def test_a_save_can_be_written_after_someone_else_started_playing(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        device.current_player = device.group.players.create(nickname="Nova")
        device.save()

        response = self.write(as_device(device), session, self.new_id())

        assert response.status_code == 200
        assert Save.objects.get().player == session.player

    def test_writing_the_same_save_again_changes_nothing(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        browser, save_id = as_device(device), self.new_id()
        self.write(browser, session, save_id)

        response = self.write(browser, session, save_id)

        assert response.status_code == 200
        assert Save.objects.count() == 1

    def test_a_different_save_under_a_used_id_is_422(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        browser, save_id = as_device(device), self.new_id()
        self.write(browser, session, save_id)

        response = self.write(browser, session, save_id, data={"chapter": "gate"})

        assert response.status_code == 422
        assert response.json() == {"error": SaveKeeper.ID_REUSED}

    def test_a_save_in_another_players_session_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        session: Session,
        group: Group,
    ) -> None:
        nova = Player.objects.create(group=group, nickname="Nova")

        response = as_device(device).put(
            self.path_for(nova.id, self.new_id()),
            data=self.body_for(session),
            content_type="application/json",
        )

        assert response.status_code == 422
        assert response.json() == {"error": SaveKeeper.NOT_THEIR_SESSION}
        assert not Save.objects.exists()

    def test_a_save_whose_session_hasnt_arrived_is_404_and_says_to_send_it(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        missing = PrefixedId.generate(IdPrefix.SESSION)

        response = as_device(device).put(
            self.path_for(session.player_id, self.new_id()),
            data={**self.body_for(session), "session": missing},
            content_type="application/json",
        )

        assert response.status_code == 404
        assert missing in response.json()["error"]

    def test_data_over_64_kb_is_413(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        response = self.write(
            as_device(device), session, self.new_id(), data="x" * SaveKeeper.MOST_BYTES
        )

        assert response.status_code == 413
        assert response.json() == {"error": SaveKeeper.TOO_BIG}
        assert not Save.objects.exists()

    def test_a_save_that_doesnt_match_is_422_and_says_why(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        browser, player_id = as_device(device), session.player_id
        good = self.body_for(session)
        without_data = {name: value for name, value in good.items() if name != "data"}
        time_sentence = "savedAt must be a time like 2026-12-17T18:30:00Z"
        cases = [
            (self.path_for(player_id, self.new_id()), without_data, "data is missing"),
            (
                self.path_for(player_id, self.new_id()),
                {**good, "savedAt": "just now"},
                time_sentence,
            ),
            (
                self.path_for(player_id, session.id),
                good,
                f"“{session.id}” is not a save id",
            ),
            (
                self.path_for(player_id, self.new_id(), game="Tic_Tac_Toe"),
                good,
                GameSlug.NOT_A_SLUG,
            ),
            (
                self.path_for(session.id, self.new_id()),
                good,
                f"“{session.id}” is not a player id",
            ),
        ]

        for path, body, sentence in cases:
            response = browser.put(path, data=body, content_type="application/json")

            assert response.status_code == 422
            assert response.json() == {"error": sentence}
        assert not Save.objects.exists()

    def test_writing_needs_a_device_that_has_joined(
        self, lobby: Client, session: Session
    ) -> None:
        assert self.write(lobby, session, self.new_id()).status_code == 401
        assert not Save.objects.exists()

    def test_writing_from_another_site_is_403(
        self, client: Client, device: Device, session: Session
    ) -> None:
        client.cookies[settings.DEVICE_COOKIE_NAME] = DeviceCookie.for_device(
            device.id
        ).value

        assert self.write(client, session, self.new_id()).status_code == 403
        assert not Save.objects.exists()
