import pytest

from conduit.core.errors import ApiError, InvalidId
from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.groups.models import Group
from conduit.runs.models import Run
from conduit.runs.services import GroupRuns


@pytest.mark.django_db
class TestGroupRuns:
    def test_finds_a_run_played_in_the_group(self, group: Group, run: Run) -> None:
        assert GroupRuns(group.id).find(run.id) == run

    def test_a_run_that_hasnt_arrived_says_to_send_it_first(self, group: Group) -> None:
        missing = PrefixedId.generate(IdPrefix.RUN)

        with pytest.raises(ApiError) as refusal:
            GroupRuns(group.id).find(missing)

        assert refusal.value.status == 404
        assert refusal.value.message == (
            f"Run {missing} isn't here yet, or it belongs to another group. "
            "Send it first"
        )

    def test_another_groups_run_is_no_such_thing(self, run: Run) -> None:
        with pytest.raises(ApiError) as refusal:
            GroupRuns(Group.objects.create().id).find(run.id)

        assert refusal.value.status == 404

    def test_refuses_an_id_that_isnt_a_run_id(
        self, group: Group, session: Session
    ) -> None:
        with pytest.raises(InvalidId):
            GroupRuns(group.id).find(session.id)
