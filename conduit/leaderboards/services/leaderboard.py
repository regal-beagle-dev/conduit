from collections.abc import Iterator
from functools import cached_property
from zoneinfo import ZoneInfo

from django.db.models import QuerySet

from conduit.core.errors import ApiError
from conduit.core.slugs import GameSlug
from conduit.events.services import FinishReading, PlayedRuns, RunState, RunStatus
from conduit.leaderboards.services.leaderboard_by import LeaderboardBy
from conduit.leaderboards.services.standing import Standing
from conduit.runs.models import Run
from conduit.runs.services import RunPeriod


class Leaderboard:
    MOST_LISTED = 20

    def __init__(
        self,
        game: str,
        players: QuerySet,
        by: LeaderboardBy,
        period: RunPeriod,
    ) -> None:
        if not GameSlug.is_valid(game):
            raise ApiError(422, GameSlug.NOT_A_SLUG)
        self.game = game
        self.players = players
        self.by = by
        self.period = period

    @cached_property
    def leaders(self) -> list[Standing]:
        standings: dict[str, Standing] = {}
        for played in self._statuses():
            if played.state() != RunState.COMPLETE:
                continue
            player = played.run.session.player
            standing = standings.setdefault(player.id, self.by.standing_for(player))
            standing.count(FinishReading(played.finish.data), played.finish.at)
        placed = [standing for standing in standings.values() if standing.is_placed]
        placed.sort(key=lambda each: (-each.value, each.at, each.player.id))
        return placed[: self.MOST_LISTED]

    def _statuses(self) -> Iterator[RunStatus]:
        of_the_game = Run.objects.filter(
            game=self.game, session__player__in=self.players
        ).select_related("session__player")
        for zone in self._zones_the_players_live_in():
            theirs = of_the_game.filter(session__player__time_zone=zone)
            on_their_days = self.period.runs_started_in(theirs, ZoneInfo(zone))
            yield from PlayedRuns(on_their_days).statuses()

    def _zones_the_players_live_in(self) -> QuerySet:
        return self.players.order_by().values_list("time_zone", flat=True).distinct()
