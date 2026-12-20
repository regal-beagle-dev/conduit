from django.test import Client

from conduit.events.models import SetAsideEvent
from conduit.runs.models import Run


class TestSetAsideEventAdmin:
    LIST = "/admin/events/setasideevent/"

    @staticmethod
    def set_aside(run: Run, reason: str = "id must be an event id") -> SetAsideEvent:
        return SetAsideEvent.objects.create(
            run=run, data={"seq": 4, "type": "level", "level": "maze"}, reason=reason
        )

    def test_lists_each_event_with_why_and_whose_it_was(
        self, signed_in: Client, run: Run
    ) -> None:
        self.set_aside(run)

        page = signed_in.get(self.LIST).content.decode()

        assert "id must be an event id" in page
        assert "tic-tac-toe" in page
        assert "Comet" in page

    def test_calls_the_page_by_the_arcades_name_for_it(
        self, signed_in: Client, run: Run
    ) -> None:
        assert "<h1>Set-aside events</h1>" in signed_in.get(self.LIST).content.decode()

    def test_an_events_page_shows_it_as_it_was_sent(
        self, signed_in: Client, run: Run
    ) -> None:
        kept = self.set_aside(run)

        page = signed_in.get(f"{self.LIST}{kept.pk}/change/").content.decode()

        assert "&quot;level&quot;: &quot;maze&quot;" in page
        assert run.id in page

    def test_can_be_narrowed_to_one_reason(self, signed_in: Client, run: Run) -> None:
        self.set_aside(run, "id must be an event id")
        self.set_aside(run, "seq 2 is already taken by another event")

        page = signed_in.get(
            f"{self.LIST}?reason__exact=id+must+be+an+event+id"
        ).content.decode()

        assert "1 set-aside event" in page

    def test_the_pile_can_only_be_read(self, signed_in: Client, run: Run) -> None:
        kept = self.set_aside(run)
        page = f"{self.LIST}{kept.pk}/"

        assert signed_in.get(f"{self.LIST}add/").status_code == 403
        assert signed_in.post(f"{page}change/", {"reason": "gone"}).status_code == 403
        assert signed_in.post(f"{page}delete/", {"post": "yes"}).status_code == 403
        kept.refresh_from_db()
        assert kept.reason == "id must be an event id"
