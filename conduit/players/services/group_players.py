from conduit.core.ids import IdPrefix
from conduit.core.services import GroupScope
from conduit.players.models import Player


class GroupPlayers(GroupScope):
    def __init__(self, group_id: str) -> None:
        super().__init__(Player.objects.filter(group_id=group_id), IdPrefix.PLAYER)
