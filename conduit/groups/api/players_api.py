from django.db.models import QuerySet
from django.http import HttpRequest
from ninja import PatchDict, Router, Status

from conduit.groups.api.schemas import (
    PlayerListSchemaOutbound,
    PlayerSchemaInbound,
    PlayerSchemaOutbound,
)
from conduit.groups.auth import DeviceAuth
from conduit.groups.models import Player
from conduit.groups.services import GroupScope, PlayerRoster

router = Router(auth=DeviceAuth())


@router.get("/players", response=PlayerListSchemaOutbound)
def list_players(request: HttpRequest) -> dict[str, QuerySet[Player]]:
    return {"players": GroupScope(request.auth.group_id).players()}


@router.post("/players", response={201: PlayerSchemaOutbound})
def add_player(request: HttpRequest, payload: PlayerSchemaInbound) -> Status[Player]:
    roster = PlayerRoster(request.auth.group_id)
    return Status(201, roster.add(payload.nickname, payload.avatar))


@router.patch("/players/{player_id}", response=PlayerSchemaOutbound)
def change_player(
    request: HttpRequest, player_id: str, payload: PatchDict[PlayerSchemaInbound]
) -> Player:
    player = GroupScope(request.auth.group_id).player(player_id)
    return PlayerRoster(request.auth.group_id).change(player, payload)
