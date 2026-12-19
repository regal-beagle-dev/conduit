from datetime import datetime

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix
from conduit.core.services import GroupSessions
from conduit.core.times import ContractTime
from conduit.runs.models import Run


class RunRecorder:
    TAKEN = "That run already belongs to another session or game"

    def __init__(self, group_id: str) -> None:
        self.group_id = group_id

    def record(
        self,
        run_id: str,
        session_id: str,
        game: str,
        version: str,
        started_at: datetime,
    ) -> Run:
        InvalidId.raise_unless_valid(run_id, IdPrefix.RUN)
        session = GroupSessions(self.group_id).find(session_id)
        run, _ = Run.objects.get_or_create(
            id=run_id,
            defaults={
                "session": session,
                "game": game,
                "version": version,
                "started_at": ContractTime.no_later_than_now(started_at),
            },
        )
        if (run.session_id, run.game) != (session.id, game):
            raise ApiError(422, self.TAKEN)
        return run
