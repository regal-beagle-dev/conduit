import re
from datetime import UTC, datetime
from typing import Any

from play_through.arcade_response import ArcadeResponse
from play_through.device_made_id import DeviceMadeId
from play_through.step_failed import StepFailed


class Story:
    ID = re.compile(r"[a-z]{3}_[0-9A-Za-z]{24}")
    TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")

    def expect(self, response: ArcadeResponse, status: int, what: str) -> None:
        self.check(
            response.status == status,
            f"{what} answered {response.status}, not {status}: {response.body}",
        )

    def event(
        self, seq: int, kind: str, at: datetime | None = None, **data: Any
    ) -> dict[str, Any]:
        return {
            "id": DeviceMadeId.new("evt"),
            "seq": seq,
            "at": self.as_javascript_writes(at or datetime.now(UTC)),
            "type": kind,
            **data,
        }

    def answer(
        self, seq: int, picked: str, ms: int, at: datetime | None = None
    ) -> dict[str, Any]:
        asked = {"question": "7 × 8", "choices": ["54", "56"], "correct": "56"}
        return self.event(
            seq,
            "answer",
            at,
            skill="made-up.skill",
            **asked,
            picked=picked,
            attempt=1,
            ms=ms,
        )

    def now_as_javascript_writes_it(self) -> str:
        return self.as_javascript_writes(datetime.now(UTC))

    @staticmethod
    def as_javascript_writes(moment: datetime) -> str:
        return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")

    @staticmethod
    def without_seconds(game: dict[str, Any]) -> dict[str, Any]:
        return {name: value for name, value in game.items() if name != "seconds"}

    @staticmethod
    def check(passed: bool, complaint: str) -> None:
        if not passed:
            raise StepFailed(complaint)

    @staticmethod
    def done(what: str) -> None:
        print(f"ok    {what}")
