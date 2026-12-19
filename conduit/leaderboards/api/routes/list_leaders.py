from datetime import date
from typing import Annotated

from django.http import HttpRequest
from ninja import Path, Query
from pydantic import BeforeValidator

from conduit.core.api import RouteResponses
from conduit.core.times import InboundDay
from conduit.leaderboards.api.routes.router import router
from conduit.leaderboards.api.schemas import LeaderboardSchemaOutbound
from conduit.leaderboards.services import Leaderboard, LeaderboardBy
from conduit.players.services import GroupPlayers
from conduit.runs.services import RunPeriod


@router.get(
    "/games/{game}/leaders",
    summary="List a game's leaders: the group's players by score, wins or a stat",
    response=RouteResponses.of(200, LeaderboardSchemaOutbound, errors=[401, 422]),
)
def list_leaders(
    request: HttpRequest,
    game: str = Path(..., description="The game's folder name, such as tic-tac-toe"),
    by: str = Query(
        LeaderboardBy.SCORE,
        description=(
            "What to rank by: score or stats.<name> for each player's best, "
            "or wins for how many"
        ),
    ),
    first_day: Annotated[date | None, BeforeValidator(InboundDay.validate)] = Query(
        None,
        alias="from",
        description="The first day to include, where each player lives",
    ),
    last_day: Annotated[date | None, BeforeValidator(InboundDay.validate)] = Query(
        None,
        alias="to",
        description="The last day to include, where each player lives",
    ),
) -> Leaderboard:
    players = GroupPlayers(request.auth.group_id).all()
    return Leaderboard(game, players, LeaderboardBy(by), RunPeriod(first_day, last_day))
