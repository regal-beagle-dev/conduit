from datetime import datetime
from functools import cached_property

from conduit.events.models import Event
from conduit.events.services import AnswerReading, PlayedRuns, RunStatus
from conduit.players.models import Player
from conduit.reports.services.game_tally import GameTally
from conduit.reports.services.skill_tally import SkillTally
from conduit.runs.models import Run
from conduit.runs.services import RunPeriod


class PlayerReport:
    def __init__(
        self, player: Player, period: RunPeriod, now: datetime | None = None
    ) -> None:
        self.player = player
        self.period = period
        self.now = now

    @property
    def runs(self) -> int:
        return sum(game.runs for game in self.games)

    @property
    def seconds(self) -> int:
        return sum(game.seconds for game in self.games)

    @property
    def games(self) -> list[GameTally]:
        return sorted(self._tallies[0].values(), key=lambda game: game.game)

    @property
    def skills(self) -> list[SkillTally]:
        return sorted(self._tallies[1].values(), key=lambda skill: skill.skill)

    @cached_property
    def _tallies(self) -> tuple[dict[str, GameTally], dict[str, SkillTally]]:
        games: dict[str, GameTally] = {}
        skills: dict[str, SkillTally] = {}
        for played in self._statuses():
            run, state = played.run, played.state(self.now)
            games.setdefault(run.game, GameTally(run.game)).add(
                run, played.events, state
            )
            for event in played.events:
                answer = AnswerReading(event.data)
                if event.type == Event.ANSWER and answer.counts:
                    skills.setdefault(answer.skill, SkillTally(answer.skill)).add(
                        answer
                    )
        return games, skills

    def _statuses(self) -> list[RunStatus]:
        played = Run.objects.filter(session__player=self.player)
        in_the_period = self.period.runs_started_in(played, self.player.zone)
        return PlayedRuns(in_the_period).statuses()
