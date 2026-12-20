from datetime import timedelta
from typing import Any

from django.contrib.admin.utils import quote
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.devices.models import Device
from conduit.events.models import Event, SetAsideEvent
from conduit.runs.models import Run


class TestRunAdmin:
    LIST = "/admin/runs/run/"

    @staticmethod
    def page_for(run: Run) -> str:
        return f"/admin/runs/run/{quote(run.id)}/change/"

    @staticmethod
    def happened(run: Run, seq: int, kind: str = "level", **data: Any) -> Event:
        return Event.objects.create(
            id=PrefixedId.generate(IdPrefix.EVENT),
            run=run,
            seq=seq,
            at=run.started_at + timedelta(seconds=seq),
            type=kind,
            data=data,
        )

    @staticmethod
    def another_run(session: Session, game: str = "tic-tac-toe") -> Run:
        return Run.objects.create(
            id=PrefixedId.generate(IdPrefix.RUN),
            session=session,
            game=game,
            version="v1.0.1",
            started_at=session.started_at,
        )

    def test_lists_each_run_with_its_game_player_and_state(
        self, signed_in: Client, run: Run
    ) -> None:
        self.happened(run, 1, "finish", outcome="won", score=1200)

        page = signed_in.get(self.LIST).content.decode()

        assert "tic-tac-toe" in page
        assert "Comet" in page
        assert '<span class="arcade-pill arcade-pill--complete">Complete</span>' in page
        assert "won" in page
        assert "1200" in page

    def test_a_run_with_an_event_missing_is_incomplete_and_shows_no_win(
        self, signed_in: Client, run: Run
    ) -> None:
        self.happened(run, 2, "finish", outcome="won", score=1200)

        page = signed_in.get(self.LIST).content.decode()

        assert "arcade-pill--incomplete" in page
        assert "arcade-pill--complete" not in page
        assert "1200" not in page
        assert ">won<" not in page

    def test_a_run_just_started_is_being_played(
        self, signed_in: Client, run: Run
    ) -> None:
        page = signed_in.get(self.LIST).content.decode()

        assert '<span class="arcade-pill arcade-pill--playing">Playing</span>' in page

    def test_a_run_long_silent_is_abandoned(self, signed_in: Client, run: Run) -> None:
        Run.objects.filter(pk=run.pk).update(
            started_at=run.started_at - timedelta(hours=2)
        )

        page = signed_in.get(self.LIST).content.decode()

        assert "arcade-pill--abandoned" in page

    def test_a_runs_page_shows_who_played_where_and_how_it_ended(
        self, signed_in: Client, run: Run, device: Device
    ) -> None:
        Device.objects.filter(pk=device.pk).update(name="Kitchen laptop")
        self.happened(run, 1, "finish", outcome="tied", score=7)

        page = signed_in.get(self.page_for(run)).content.decode()

        for shown in ("tic-tac-toe", "v1.0.1", "Comet", "Kitchen laptop", run.id):
            assert shown in page
        assert "arcade-pill--complete" in page
        assert "tied" in page

    def test_a_runs_page_lists_what_happened_in_order_as_it_was_sent(
        self, signed_in: Client, run: Run
    ) -> None:
        self.happened(run, 2, "finish", outcome="won")
        self.happened(run, 1, "answer", question="7 × 8", picked="54")

        page = signed_in.get(self.page_for(run)).content.decode()

        assert "What happened, in order" in page
        assert "&quot;question&quot;: &quot;7 × 8&quot;" in page
        assert page.index("&quot;question&quot;") < page.index("&quot;outcome&quot;")

    def test_a_runs_page_shows_what_was_set_aside_from_it_and_why(
        self, signed_in: Client, run: Run
    ) -> None:
        SetAsideEvent.objects.create(
            run=run, data={"seq": 4, "type": "level"}, reason="id must be an event id"
        )

        page = signed_in.get(self.page_for(run)).content.decode()

        assert "Set aside from this run" in page
        assert "id must be an event id" in page
        assert "&quot;seq&quot;: 4" in page

    def test_what_a_game_sent_cant_put_markup_in_the_page(
        self, signed_in: Client, run: Run
    ) -> None:
        self.happened(run, 1, "answer", question="<script>alert(1)</script>")

        page = signed_in.get(self.page_for(run)).content.decode()

        assert "<script>alert(1)</script>" not in page
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page

    def test_can_be_narrowed_to_one_game(
        self, signed_in: Client, run: Run, session: Session
    ) -> None:
        self.another_run(session, "escape-moria")

        everything = signed_in.get(self.LIST).content.decode()
        narrowed = signed_in.get(f"{self.LIST}?game__exact=escape-moria")

        assert "2 runs" in everything
        assert "1 run" in narrowed.content.decode()
        assert [each.game for each in narrowed.context["cl"].result_list] == [
            "escape-moria"
        ]

    def test_can_be_searched_by_player(self, signed_in: Client, run: Run) -> None:
        found = signed_in.get(f"{self.LIST}?q=comet").context["cl"].result_list
        not_found = signed_in.get(f"{self.LIST}?q=vega").context["cl"].result_list

        assert list(found) == [run]
        assert list(not_found) == []

    def test_a_run_and_its_events_cant_be_changed_added_or_deleted(
        self, signed_in: Client, run: Run
    ) -> None:
        event = self.happened(run, 1, "finish", outcome="lost")
        posted = {
            "game": "another-game",
            "events-TOTAL_FORMS": "1",
            "events-INITIAL_FORMS": "1",
            "events-0-id": event.id,
            "events-0-type": "level",
            "events-0-DELETE": "on",
        }

        assert signed_in.post(self.page_for(run), posted).status_code == 403
        assert signed_in.get("/admin/runs/run/add/").status_code == 403
        assert (
            signed_in.post(
                f"/admin/runs/run/{quote(run.id)}/delete/", {"post": "yes"}
            ).status_code
            == 403
        )
        event.refresh_from_db()
        run.refresh_from_db()
        assert (run.game, event.type) == ("tic-tac-toe", "finish")

    def test_a_runs_page_has_no_fields_to_fill_in(
        self, signed_in: Client, run: Run
    ) -> None:
        self.happened(run, 1)

        page = signed_in.get(self.page_for(run)).content.decode()

        assert 'name="game"' not in page
        assert 'name="events-0-type"' not in page
        assert 'name="_save"' not in page

    def test_the_list_takes_no_more_queries_as_runs_are_added(
        self,
        signed_in: Client,
        run: Run,
        session: Session,
        django_assert_max_num_queries: DjangoAssertNumQueries,
    ) -> None:
        self.happened(run, 1, "finish", outcome="won")
        signed_in.get(self.LIST)
        for _ in range(8):
            self.happened(self.another_run(session), 1, "finish", outcome="won")

        with django_assert_max_num_queries(9):
            assert signed_in.get(self.LIST).status_code == 200
