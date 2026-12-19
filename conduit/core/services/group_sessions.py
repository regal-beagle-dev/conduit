from conduit.core.ids import IdPrefix
from conduit.core.models import Session
from conduit.core.services.group_scope import GroupScope


class GroupSessions(GroupScope):
    NO_SUCH = (
        "Session {id} isn't here yet, or it belongs to another group. Send it first"
    )

    def __init__(self, group_id: str) -> None:
        in_group = Session.objects.filter(device__group_id=group_id)
        super().__init__(in_group, IdPrefix.SESSION)
