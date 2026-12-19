from conduit.core.ids import IdPrefix
from conduit.core.services import GroupScope
from conduit.runs.models import Run


class GroupRuns(GroupScope):
    NO_SUCH = "Run {id} isn't here yet, or it belongs to another group. Send it first"

    def __init__(self, group_id: str) -> None:
        in_group = Run.objects.filter(session__device__group_id=group_id)
        super().__init__(in_group, IdPrefix.RUN)
