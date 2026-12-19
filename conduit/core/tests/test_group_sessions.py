import pytest
from django.utils import timezone

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.core.services import GroupSessions
from conduit.devices.models import Device
from conduit.groups.models import Group
from conduit.players.models import Player


@pytest.mark.django_db
class TestGroupSessions:
    def test_finds_a_session_played_in_the_group(
        self, group: Group, session: Session
    ) -> None:
        assert GroupSessions(group.id).find(session.id) == session

    def test_a_session_that_hasnt_arrived_says_to_send_it_first(
        self, group: Group
    ) -> None:
        missing = PrefixedId.generate(IdPrefix.SESSION)

        with pytest.raises(ApiError) as refusal:
            GroupSessions(group.id).find(missing)

        assert refusal.value.status == 404
        assert refusal.value.message == (
            f"Session {missing} isn't here yet, or it belongs to another group. "
            "Send it first"
        )

    def test_another_groups_session_is_no_such_thing(self, group: Group) -> None:
        elsewhere = Group.objects.create()
        theirs = Session.objects.create(
            id=PrefixedId.generate(IdPrefix.SESSION),
            device=Device.objects.create(
                id=PrefixedId.generate(IdPrefix.DEVICE), group=elsewhere
            ),
            player=Player.objects.create(group=elsewhere, nickname="Vega"),
            started_at=timezone.now(),
        )

        with pytest.raises(ApiError) as refusal:
            GroupSessions(group.id).find(theirs.id)

        assert refusal.value.status == 404

    def test_refuses_an_id_that_isnt_a_session_id(
        self, group: Group, player: Player
    ) -> None:
        with pytest.raises(InvalidId):
            GroupSessions(group.id).find(player.id)
