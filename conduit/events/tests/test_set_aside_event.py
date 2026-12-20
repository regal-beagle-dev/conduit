import pytest
from django.db.models import ProtectedError

from conduit.events.models import SetAsideEvent
from conduit.runs.models import Run


@pytest.mark.django_db
class TestSetAsideEvent:
    @pytest.mark.parametrize(
        "anything", [{"seq": "seven"}, [1, 2], "just text", 42, None]
    )
    def test_keeps_whatever_arrived_however_broken(
        self, run: Run, anything: object
    ) -> None:
        kept = SetAsideEvent.objects.create(
            run=run, data=anything, reason="seq must be a whole number, 1 or more"
        )

        kept.refresh_from_db()
        assert kept.data == anything

    def test_keeps_the_reason_and_when_it_arrived(self, run: Run) -> None:
        kept = SetAsideEvent.objects.create(run=run, data={}, reason="id is missing")

        assert str(kept) == "id is missing"
        assert kept.created_at is not None
        assert list(run.set_aside_events.all()) == [kept]

    def test_is_called_a_set_aside_event(self) -> None:
        assert SetAsideEvent._meta.verbose_name == "set-aside event"
        assert SetAsideEvent._meta.verbose_name_plural == "set-aside events"

    def test_keeps_its_run_from_being_deleted(self, run: Run) -> None:
        SetAsideEvent.objects.create(run=run, data={}, reason="id is missing")

        with pytest.raises(ProtectedError):
            run.delete()
