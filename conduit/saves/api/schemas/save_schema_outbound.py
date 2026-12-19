from datetime import datetime
from typing import Annotated

from pydantic import Field, PlainSerializer

from conduit.core.ids import IdPrefix, PrefixedId
from conduit.core.times import ContractTime
from conduit.saves.api.schemas.base_save_schema import BaseSaveSchema


class SaveSchemaOutbound(BaseSaveSchema):
    id: str = Field(
        description="The id the device made for this version of the save",
        examples=["sav_qNlm4NsbqLtOUaug2L5uOe16"],
        pattern=PrefixedId.database_pattern(IdPrefix.SAVE),
    )
    session: str = Field(
        alias="session_id",
        description="The session the game was saved in",
        examples=["ses_gia2h14tN0X6W5tQHHZjDGyu"],
    )
    savedAt: Annotated[
        datetime,
        PlainSerializer(ContractTime.format_with_its_fraction, return_type=str),
    ] = Field(
        alias="saved_at",
        description="When the game saved, in UTC. The newest save is the current one",
        examples=["2026-12-17T18:40:00Z"],
    )
