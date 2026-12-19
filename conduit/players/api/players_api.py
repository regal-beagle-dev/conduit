from django.db.models import QuerySet
from django.http import HttpRequest
from ninja import PatchDict, Router, Status

from conduit.devices.auth import DeviceAuth
from conduit.players.api.schemas import (
    PlayerListSchemaOutbound,
    PlayerSchemaInbound,
    PlayerSchemaOutbound,
)
from conduit.players.models import Player
from conduit.players.services import GroupPlayers, PlayerRoster

router = Router(auth=DeviceAuth())


@router.get("/players", response=PlayerListSchemaOutbound)
def list_players(request: HttpRequest) -> dict[str, QuerySet[Player]]:
    return {"players": GroupPlayers(request.auth.group_id).all()}


@router.post("/players", response={201: PlayerSchemaOutbound})
def add_player(request: HttpRequest, payload: PlayerSchemaInbound) -> Status[Player]:
    roster = PlayerRoster(request.auth.group_id)
    return Status(201, roster.add(payload.nickname, payload.avatar))


@router.patch("/players/{player_id}", response=PlayerSchemaOutbound)
def change_player(
    request: HttpRequest, player_id: str, payload: PatchDict[PlayerSchemaInbound]
) -> Player:
    player = GroupPlayers(request.auth.group_id).find(player_id)
    return PlayerRoster(request.auth.group_id).change(player, payload)
