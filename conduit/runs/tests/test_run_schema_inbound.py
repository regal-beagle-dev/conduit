from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from conduit.core.slugs import GameSlug
from conduit.core.times import InboundTime
from conduit.runs.api.schemas import RunSchemaInbound


class TestRunSchemaInbound:
    BODY = {
        "session": "ses_gia2h14tN0X6W5tQHHZjDGyu",
        "room": None,
        "game": "tic-tac-toe",
        "version": "v1.0.1",
        "startedAt": "2026-12-17T18:30:00Z",
    }

    def test_takes_the_contracts_example(self) -> None:
        run = RunSchemaInbound(**self.BODY)

        assert (run.session, run.room, run.game, run.version, run.startedAt) == (
            "ses_gia2h14tN0X6W5tQHHZjDGyu",
            None,
            "tic-tac-toe",
            "v1.0.1",
            datetime(2026, 12, 17, 18, 30, 0, tzinfo=UTC),
        )

    def test_takes_a_run_that_leaves_the_room_out(self) -> None:
        body = {name: value for name, value in self.BODY.items() if name != "room"}

        assert RunSchemaInbound(**body).room is None

    @pytest.mark.parametrize("room", ["rom_2EPRDw3pe1X3GnxBfUpHgo30", {}, 0])
    def test_refuses_a_room_until_multiplayer_exists(self, room: object) -> None:
        with pytest.raises(ValidationError) as refusal:
            RunSchemaInbound(**{**self.BODY, "room": room})

        assert refusal.value.errors()[0]["type"] == "none_required"

    @pytest.mark.parametrize("game", ["tic-tac-toe", "moria2", "a", "g" * 63])
    def test_takes_any_game_named_like_a_folder(self, game: str) -> None:
        assert RunSchemaInbound(**{**self.BODY, "game": game}).game == game

    @pytest.mark.parametrize(
        "game",
        ["", "Tic-Tac-Toe", "tic tac toe", "tic_tac_toe", "tic-tac-toe\n", "g" * 64],
    )
    def test_refuses_a_game_that_isnt_named_like_a_folder(self, game: str) -> None:
        with pytest.raises(ValidationError) as refusal:
            RunSchemaInbound(**{**self.BODY, "game": game})

        assert GameSlug.NOT_A_SLUG in str(refusal.value)

    def test_trims_the_space_around_a_version(self) -> None:
        assert RunSchemaInbound(**{**self.BODY, "version": " v1.0.1 "}).version == (
            "v1.0.1"
        )

    @pytest.mark.parametrize("version", ["", "   "])
    def test_refuses_a_blank_version(self, version: str) -> None:
        with pytest.raises(ValidationError) as refusal:
            RunSchemaInbound(**{**self.BODY, "version": version})

        assert "version must not be blank" in str(refusal.value)

    @pytest.mark.parametrize("missing", ["session", "game", "version", "startedAt"])
    def test_needs_everything_but_the_room(self, missing: str) -> None:
        body = {name: value for name, value in self.BODY.items() if name != missing}

        with pytest.raises(ValidationError) as refusal:
            RunSchemaInbound(**body)

        assert refusal.value.errors()[0]["type"] == "missing"

    def test_refuses_a_start_that_isnt_an_iso_time(self) -> None:
        with pytest.raises(ValidationError) as refusal:
            RunSchemaInbound(**{**self.BODY, "startedAt": "at teatime"})

        assert refusal.value.errors()[0]["type"] == InboundTime.ERROR_TYPE
