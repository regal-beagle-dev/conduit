from collections import defaultdict
from datetime import datetime
from functools import cached_property

from conduit.events.models import Event
from conduit.events.services import RunStatus
from conduit.players.models import Player
from conduit.reports.services.answer_reading import AnswerReading
from conduit.reports.services.game_tally import GameTally
from conduit.reports.services.report_period import ReportPeriod
from conduit.reports.services.skill_tally import SkillTally
from conduit.runs.models import Run


class PlayerReport:
    def __init__(
        self, player: Player, period: ReportPeriod, now: datetime | None = None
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
        for run, events in self._runs_with_their_events():
            state = RunStatus(run, events).state(self.now)
            games.setdefault(run.game, GameTally(run.game)).add(run, events, state)
            for event in events:
                answer = AnswerReading(event.data)
                if event.type == Event.ANSWER and answer.counts:
                    skills.setdefault(answer.skill, SkillTally(answer.skill)).add(
                        answer
                    )
        return games, skills

    def _runs_with_their_events(self) -> list[tuple[Run, list[Event]]]:
        played = Run.objects.filter(session__player=self.player)
        in_the_period = self.period.runs_started_in(played)
        events_of: defaultdict[str, list[Event]] = defaultdict(list)
        for event in Event.objects.filter(run__in=in_the_period).order_by("seq"):
            events_of[event.run_id].append(event)
        return [(run, events_of[run.id]) for run in in_the_period]
