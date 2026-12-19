from ninja import Schema
from pydantic import Field


class ProfileSchemaInbound(Schema):
    id: str = Field(
        description="The player to start playing as",
        examples=["plr_2EPRDw3pe1X3GnxBfUpHgo30"],
    )
    session: str = Field(
        description="A new session id the device made for this pick",
        examples=["ses_gia2h14tN0X6W5tQHHZjDGyu"],
    )
