from datetime import UTC, datetime

import pytest

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.models import Session
from conduit.saves.api.schemas import SaveSchemaOutbound
from conduit.saves.models import Save


@pytest.mark.django_db
class TestSaveSchemaOutbound:
    @staticmethod
    def saved(session: Session, at: datetime) -> Save:
        return Save.objects.create(
            id=PrefixedId.generate(IdPrefix.SAVE),
            player=session.player,
            game="tic-tac-toe",
            session=session,
            saved_at=at,
            data={"chapter": "bridge"},
        )

    def test_is_the_contracts_four_fields(self, session: Session) -> None:
        save = self.saved(session, datetime(2026, 12, 17, 18, 40, 0, tzinfo=UTC))

        assert SaveSchemaOutbound.from_orm(save).model_dump() == {
            "data": {"chapter": "bridge"},
            "id": save.id,
            "session": session.id,
            "savedAt": "2026-12-17T18:40:00Z",
        }

    def test_keeps_the_fraction_of_a_second_the_device_sent(
        self, session: Session
    ) -> None:
        save = self.saved(
            session, datetime(2026, 12, 17, 18, 40, 0, 250_000, tzinfo=UTC)
        )

        assert SaveSchemaOutbound.from_orm(save).model_dump()["savedAt"] == (
            "2026-12-17T18:40:00.250Z"
        )
