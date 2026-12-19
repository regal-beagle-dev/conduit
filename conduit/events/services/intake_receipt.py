from dataclasses import dataclass

from conduit.events.models import SetAsideEvent


@dataclass(frozen=True)
class IntakeReceipt:
    accepted: int
    set_aside: list[SetAsideEvent]
