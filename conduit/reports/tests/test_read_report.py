from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from django.test import Client

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.events.models import Event
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.reports.services import ReportPeriod
from conduit.runs.models import Run


@pytest.mark.django_db
class TestReadReport:
    HALF_SIX = datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC)
    NOTHING_PLAYED = {"runs": 0, "seconds": 0, "games": [], "skills": []}
    AROUND_THE_17TH_IN_NEW_YORK = {
        "the-night-before": "2026-12-17T04:59:59+00:00",
        "at-midnight": "2026-12-17T05:00:00+00:00",
        "last-thing-at-night": "2026-12-18T04:59:59+00:00",
        "the-morning-after": "2026-12-18T05:00:00+00:00",
    }
    THE_17TH = {"from": "2026-12-17", "to": "2026-12-17"}

    @staticmethod
    def path_for(player_id: str, **dates: str) -> str:
        asked = "&".join(f"{name}={day}" for name, day in dates.items())
        return f"/api/v1/players/{player_id}/report" + (f"?{asked}" if asked else "")

    @classmethod
    def played(
        cls, session: Session, at: datetime | None = None, game: str = "tic-tac-toe"
    ) -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.0.1",
            started_at=at or cls.HALF_SIX,
        )

    @staticmethod
    def happened(run: Run, seq: int, kind: str, seconds: int, **data: Any) -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=run.started_at + timedelta(seconds=seconds),
            type=kind,
            data=data,
        )

    @classmethod
    def lives_in_new_york(cls, session: Session) -> None:
        Player.objects.filter(id=session.player_id).update(time_zone="America/New_York")

    @classmethod
    def played_around_the_17th_in_new_york(cls, session: Session) -> None:
        for game, started in cls.AROUND_THE_17TH_IN_NEW_YORK.items():
            cls.played(session, datetime.fromisoformat(started), game)

    @classmethod
    def games_reported(
        cls, browser: Client, session: Session, **dates: str
    ) -> set[str]:
        report = browser.get(cls.path_for(session.player_id, **dates)).json()
        return {game["game"] for game in report["games"]}

    def test_reports_what_a_player_did_in_the_contracts_shape(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        run = self.played(session, game="times-tables")
        answer = {"skill": "math.multiply", "question": "7 × 8", "correct": "56"}
        self.happened(run, 1, "answer", 10, **answer, picked="54", attempt=1, ms=4210)
        self.happened(run, 2, "answer", 20, **answer, picked="56", attempt=2, ms=2000)
        self.happened(run, 3, "answer", 30, **answer, picked="56", attempt=1, ms=3900)
        self.happened(run, 4, "finish", 95, outcome="won", score=1200)

        response = as_device(device).get(self.path_for(session.player_id))

        assert response.status_code == 200
        assert response.json() == {
            "runs": 1,
            "seconds": 95,
            "games": [
                {
                    "game": "times-tables",
                    "runs": 1,
                    "seconds": 95,
                    "won": 1,
                    "lost": 0,
                    "tied": 0,
                    "completed": 0,
                    "incomplete": 0,
                    "abandoned": 0,
                    "bestScore": 1200,
                }
            ],
            "skills": [
                {
                    "skill": "math.multiply",
                    "answers": 2,
                    "percentCorrect": 50,
                    "medianMs": 3900,
                    "missed": [{"question": "7 × 8", "times": 1, "mostPicked": "54"}],
                }
            ],
        }

    def test_a_player_who_hasnt_played_gets_an_empty_report(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).get(self.path_for(player.id))

        assert response.status_code == 200
        assert response.json() == self.NOTHING_PLAYED

    def test_a_player_who_only_played_for_fun_has_no_skills(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.happened(self.played(session), 1, "finish", 60, outcome="tied")

        report = as_device(device).get(self.path_for(session.player_id)).json()

        assert (report["runs"], report["skills"]) == (1, [])

    def test_with_no_dates_it_covers_all_time(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.played(session, datetime(2020, 1, 1, tzinfo=UTC))
        self.played(session)

        report = as_device(device).get(self.path_for(session.player_id)).json()

        assert report["runs"] == 2

    def test_both_dates_are_included_as_days_where_the_player_lives(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.lives_in_new_york(session)
        self.played_around_the_17th_in_new_york(session)

        games = self.games_reported(as_device(device), session, **self.THE_17TH)

        assert games == {"at-midnight", "last-thing-at-night"}

    def test_the_same_dates_are_different_hours_for_a_player_somewhere_else(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.played_around_the_17th_in_new_york(session)

        games = self.games_reported(as_device(device), session, **self.THE_17TH)

        assert session.player.time_zone == "UTC"
        assert games == {"the-night-before", "at-midnight"}

    def test_from_alone_reports_everything_since_that_day(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.lives_in_new_york(session)
        self.played_around_the_17th_in_new_york(session)

        games = self.games_reported(
            as_device(device), session, **{"from": "2026-12-17"}
        )

        assert games == {"at-midnight", "last-thing-at-night", "the-morning-after"}

    def test_to_alone_reports_everything_up_to_the_end_of_that_day(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.lives_in_new_york(session)
        self.played_around_the_17th_in_new_york(session)

        games = self.games_reported(as_device(device), session, to="2026-12-17")

        assert games == {"the-night-before", "at-midnight", "last-thing-at-night"}

    def test_a_period_with_nothing_in_it_is_an_empty_report(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.played(session)

        response = as_device(device).get(
            self.path_for(session.player_id, **{"from": "2027-01-01"})
        )

        assert response.status_code == 200
        assert response.json() == self.NOTHING_PLAYED

    def test_from_after_to_is_422(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        backwards = {"from": "2026-12-18", "to": "2026-12-17"}

        response = as_device(device).get(self.path_for(player.id, **backwards))

        assert response.status_code == 422
        assert response.json() == {"error": ReportPeriod.BACKWARDS}

    @pytest.mark.parametrize("name", ["from", "to"])
    @pytest.mark.parametrize(
        "not_a_day", ["yesterday", "", "0", "2026-02-30", "2026-12-17T00:00:00Z"]
    )
    def test_a_date_that_isnt_one_is_422(
        self,
        as_device: Callable[[Device], Client],
        device: Device,
        player: Player,
        name: str,
        not_a_day: str,
    ) -> None:
        response = as_device(device).get(self.path_for(player.id, **{name: not_a_day}))

        assert response.status_code == 422
        assert response.json() == {"error": f"{name} must be a date like 2026-12-17"}

    def test_the_far_ends_of_the_calendar_can_be_asked_for(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.played(session)
        forever = {"from": "0001-01-01", "to": "9999-12-31"}

        response = as_device(device).get(self.path_for(session.player_id, **forever))

        assert response.status_code == 200
        assert response.json()["runs"] == 1

    def test_anything_else_in_the_query_is_ignored(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).get(self.path_for(player.id, by="score"))

        assert response.status_code == 200

    def test_any_device_in_the_group_can_read_any_players_report(
        self, as_device: Callable[[Device], Client], group: Group, session: Session
    ) -> None:
        self.played(session)
        another_computer = Device.objects.create(
            id=PrefixedId.generate(IdPrefix.DEVICE), group=group
        )

        response = as_device(another_computer).get(self.path_for(session.player_id))

        assert response.status_code == 200
        assert response.json()["runs"] == 1

    def test_reports_only_the_player_asked_about(
        self, as_device: Callable[[Device], Client], device: Device, session: Session
    ) -> None:
        self.played(session)
        sibling = Player.objects.create(group=session.player.group, nickname="Vega")

        response = as_device(device).get(self.path_for(sibling.id))

        assert response.json() == self.NOTHING_PLAYED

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

    def test_a_report_can_only_be_read(
        self, as_device: Callable[[Device], Client], device: Device, player: Player
    ) -> None:
        response = as_device(device).post(
            self.path_for(player.id), data={}, content_type="application/json"
        )

        assert response.status_code == 405
