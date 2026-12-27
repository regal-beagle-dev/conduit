from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.slugs import GameSlug
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.groups.models import Group
from conduit.leaderboards.services import LeaderboardBy
from conduit.players.models import Player
from conduit.runs.models import Run
from conduit.runs.services import RunPeriod


@pytest.mark.django_db
class TestListLeaders:
    HALF_SIX = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)
    NOBODY = {"leaders": []}

    @staticmethod
    def path_for(game: str = "tic-tac-toe", **query: str) -> str:
        asked = "&".join(f"{name}={value}" for name, value in query.items())
        return f"/api/v1/games/{game}/leaders" + (f"?{asked}" if asked else "")

    @pytest.fixture
    def joined(self, group: Group, device: Device) -> Any:
        def add(nickname: str, time_zone: str = "UTC") -> Session:
            player = Player.objects.create(
                group=group, nickname=nickname, time_zone=time_zone
            )
            return Session.objects.create(
                id=PrefixedId.generate(IdPrefix.SESSION),
                device=device,
                player=player,
                started_at=self.HALF_SIX,
            )

        return add

    @classmethod
    def finished(
        cls,
        session: Session,
        at: datetime | None = None,
        game: str = "tic-tac-toe",
        **finish: Any,
    ) -> Event:
        run = Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.0.1",
            started_at=at or cls.HALF_SIX,
        )
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=1,
            at=run.started_at + timedelta(minutes=14),
            type="finish",
            data=finish,
        )

    @staticmethod
    def placings(response: Any) -> list[tuple[str, int]]:
        return [
            (leader["player"]["nickname"], leader["value"])
            for leader in response.json()["leaders"]
        ]

    def test_lists_the_leaders_in_the_contracts_shape(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.finished(session, outcome="won", score=1200)

        response = as_device(device).get(self.path_for())

        assert response.status_code == 200
        assert response.json() == {
            "leaders": [
                {
                    "player": {
                        "id": session.player_id,
                        "nickname": "Comet",
                        "avatar": {},
                        "timeZone": "UTC",
                        "points": 0,
                    },
                    "value": 1200,
                    "at": "2026-12-17T18:44:00Z",
                }
            ]
        }

    def test_with_no_by_it_ranks_by_score(
        self, as_device: Callable[[Device], Client], device: Device, joined: Any
    ) -> None:
        self.finished(joined("Comet"), outcome="lost", score=1200)
        self.finished(joined("Vega"), outcome="won", score=300)

        plain = as_device(device).get(self.path_for())
        by_score = as_device(device).get(self.path_for(by="score"))

        assert self.placings(plain) == [("Comet", 1200), ("Vega", 300)]
        assert plain.json() == by_score.json()

    def test_by_wins_ranks_by_how_many_each_player_won(
        self, as_device: Callable[[Device], Client], device: Device, joined: Any
    ) -> None:
        comet, vega = joined("Comet"), joined("Vega")
        self.finished(comet, outcome="won", score=1200)
        self.finished(vega, outcome="won", score=1)
        self.finished(vega, outcome="won", score=1)

        response = as_device(device).get(self.path_for(by="wins"))

        assert self.placings(response) == [("Vega", 2), ("Comet", 1)]

    def test_by_a_stat_ranks_by_each_players_best_of_it(
        self, as_device: Callable[[Device], Client], device: Device, joined: Any
    ) -> None:
        self.finished(joined("Comet"), score=1200, stats={"goblins": 3})
        self.finished(joined("Vega"), score=1, stats={"goblins": 12})

        response = as_device(device).get(self.path_for(by="stats.goblins"))

        assert self.placings(response) == [("Vega", 12), ("Comet", 3)]

    @pytest.mark.parametrize("by", ["points", "", "stats.", "Score"])
    def test_a_by_it_doesnt_know_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        by: str,
    ) -> None:
        response = as_device(device).get(self.path_for(by=by))

        assert response.status_code == 422
        assert response.json() == {"error": LeaderboardBy.UNKNOWN}

    def test_a_game_nobody_has_played_has_an_empty_board(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.finished(session, score=1200)

        response = as_device(device).get(self.path_for("a-game-nobody-made"))

        assert response.status_code == 200
        assert response.json() == self.NOBODY

    def test_a_game_that_isnt_named_like_a_folder_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = as_device(device).get(self.path_for("Tic_Tac_Toe"))

        assert response.status_code == 422
        assert response.json() == {"error": GameSlug.NOT_A_SLUG}

    def test_from_and_to_are_days_where_each_player_lives(
        self, as_device: Callable[[Device], Client], device: Device, joined: Any
    ) -> None:
        two_in_the_morning_utc = datetime(2026, 12, 17, 2, 0, 0, tzinfo=UTC)
        self.finished(joined("Comet", "Asia/Tokyo"), two_in_the_morning_utc, score=10)
        self.finished(
            joined("Vega", "America/New_York"), two_in_the_morning_utc, score=20
        )
        browser = as_device(device)

        the_17th = browser.get(self.path_for(**{"from": "2026-12-17"}, to="2026-12-17"))
        the_16th = browser.get(self.path_for(**{"from": "2026-12-16"}, to="2026-12-16"))

        assert self.placings(the_17th) == [("Comet", 10)]
        assert self.placings(the_16th) == [("Vega", 20)]

    def test_from_alone_and_to_alone_leave_the_other_end_open(
        self, as_device: Callable[[Device], Client], device: Device, joined: Any
    ) -> None:
        comet = joined("Comet")
        self.finished(comet, datetime(2026, 12, 10, tzinfo=UTC), score=10)
        self.finished(comet, datetime(2026, 12, 20, tzinfo=UTC), score=20)
        browser = as_device(device)

        since = browser.get(self.path_for(**{"from": "2026-12-11"}))
        until = browser.get(self.path_for(to="2026-12-11"))

        assert self.placings(since) == [("Comet", 20)]
        assert self.placings(until) == [("Comet", 10)]

    def test_from_after_to_is_422(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        backwards = {"from": "2026-12-18", "to": "2026-12-17"}

        response = as_device(device).get(self.path_for(**backwards))

        assert response.status_code == 422
        assert response.json() == {"error": RunPeriod.BACKWARDS}

    @pytest.mark.parametrize("name", ["from", "to"])
    @pytest.mark.parametrize("not_a_day", ["yesterday", "0", "2026-02-30"])
    def test_a_date_that_isnt_one_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        name: str,
        not_a_day: str,
    ) -> None:
        response = as_device(device).get(self.path_for(**{name: not_a_day}))

        assert response.status_code == 422
        assert response.json() == {"error": f"{name} must be a date like 2026-12-17"}

    def test_lists_only_the_groups_players(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.finished(session, score=50)
        elsewhere = Group.objects.create()
        their_device = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=elsewhere
        )
        outsider = Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=their_device,
            player=Player.objects.create(group=elsewhere, nickname="Vega"),
            started_at=self.HALF_SIX,
        )
        self.finished(outsider, score=9000)

        ours = as_device(device).get(self.path_for())
        theirs = as_device(their_device).get(self.path_for())

        assert self.placings(ours) == [("Comet", 50)]
        assert self.placings(theirs) == [("Vega", 9000)]

    def test_lists_no_more_than_twenty(
        self, as_device: Callable[[Device], Client], device: Device, joined: Any
    ) -> None:
        for number in range(1, 23):
            self.finished(joined(f"Player {number}"), score=number)

        placings = self.placings(as_device(device).get(self.path_for()))

        assert len(placings) == 20
        assert placings[0] == ("Player 22", 22)

    def test_nobody_has_to_be_playing_to_read_the_board(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.finished(session, score=1200)
        assert device.current_player is None

        assert as_device(device).get(self.path_for()).status_code == 200

    def test_reading_needs_a_device_that_has_joined(self, client: Client) -> None:
        assert client.get(self.path_for()).status_code == 401

    def test_a_board_can_only_be_read(
        self, as_device: Callable[[Device], Client], device: Device
    ) -> None:
        response = as_device(device).post(
            self.path_for(), data={}, content_type="application/json"
        )

        assert response.status_code == 405
