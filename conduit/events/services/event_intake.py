from typing import Any

from django.db import transaction

from conduit.core.errors import ApiError
from conduit.events.models import Event, SetAsideEvent
from conduit.events.services.event_envelope import EventEnvelope
from conduit.events.services.intake_receipt import IntakeReceipt
from conduit.runs.models import Run
from conduit.runs.services import GroupRuns


class EventIntake:
    MOST_AT_ONCE = 100
    TOO_MANY = f"Send at most {MOST_AT_ONCE} events at a time"
    ID_REUSED = "this id was already used for a different event"
    SEQ_TAKEN = "seq {seq} already belongs to another event in this run"

    def __init__(self, group_id: str) -> None:
        self.group_id = group_id

    def take(self, run_id: str, raw_events: list[Any]) -> IntakeReceipt:
        if len(raw_events) > self.MOST_AT_ONCE:
            raise ApiError(413, self.TOO_MANY)
        run = GroupRuns(self.group_id).find(run_id)
        with transaction.atomic():
            self._wait_for_other_batches_of(run)
            return self._file(run, [EventEnvelope(raw) for raw in raw_events])

    @staticmethod
    def _wait_for_other_batches_of(run: Run) -> None:
        Run.objects.select_for_update().get(pk=run.pk)

    def _file(self, run: Run, envelopes: list[EventEnvelope]) -> IntakeReceipt:
        readable = [envelope for envelope in envelopes if envelope.problem is None]
        by_id = Event.objects.in_bulk([envelope.id for envelope in readable])
        seqs = [envelope.seq for envelope in readable]
        id_on_seq = dict(
            Event.objects.filter(run=run, seq__in=seqs).values_list("seq", "id")
        )
        accepted, new, set_aside = 0, [], []
        for envelope in envelopes:
            reason = envelope.problem or self._clash(envelope, run, by_id, id_on_seq)
            if reason is not None:
                set_aside.append(
                    SetAsideEvent(run=run, data=envelope.raw, reason=reason)
                )
                continue
            accepted += 1
            if envelope.id not in by_id:
                event = self._event_from(envelope, run)
                new.append(event)
                by_id[event.id] = event
                id_on_seq[event.seq] = event.id
        Event.objects.bulk_create(new)
        SetAsideEvent.objects.bulk_create(set_aside)
        return IntakeReceipt(accepted, set_aside)

    def _clash(
        self,
        envelope: EventEnvelope,
        run: Run,
        by_id: dict[str, Event],
        id_on_seq: dict[int, str],
    ) -> str | None:
        already = by_id.get(envelope.id)
        if already is not None:
            is_a_repeat = already.run_id == run.id and already.data == envelope.raw
            return None if is_a_repeat else self.ID_REUSED
        if envelope.seq in id_on_seq:
            return self.SEQ_TAKEN.format(seq=envelope.seq)
        return None

    @staticmethod
    def _event_from(envelope: EventEnvelope, run: Run) -> Event:
        return Event(
            id=envelope.id,
            run=run,
            seq=envelope.seq,
            at=envelope.at,
            type=envelope.type,
            data=envelope.raw,
        )
