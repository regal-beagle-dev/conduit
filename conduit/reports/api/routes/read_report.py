from datetime import date
from typing import Annotated

from django.http import HttpRequest
from ninja import Path, Query
from pydantic import BeforeValidator

from conduit.core.api import RouteResponses
from conduit.core.times import InboundDay
from conduit.players.services import GroupPlayers
from conduit.reports.api.routes.router import router
from conduit.reports.api.schemas import ReportSchemaOutbound
from conduit.reports.services import PlayerReport
from conduit.runs.services import RunPeriod


@router.get(
    "/players/{player_id}/report",
    summary="Report how a player is doing, over all time or between two dates",
    response=RouteResponses.of(200, ReportSchemaOutbound, errors=[401, 404, 422]),
)
def read_report(
    request: HttpRequest,
    player_id: str = Path(..., description="Any player in the group"),
    first_day: Annotated[date | None, BeforeValidator(InboundDay.validate)] = Query(
        None,
        alias="from",
        description="The first day to include, in the player's time zone",
    ),
    last_day: Annotated[date | None, BeforeValidator(InboundDay.validate)] = Query(
        None,
        alias="to",
        description="The last day to include, in the player's time zone",
    ),
) -> PlayerReport:
    player = GroupPlayers(request.auth.group_id).find(player_id)
    return PlayerReport(player, RunPeriod(player.zone, first_day, last_day))
