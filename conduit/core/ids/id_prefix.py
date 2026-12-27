from enum import StrEnum


class IdPrefix(StrEnum):
    GROUP = "grp"
    USER = "usr"
    PLAYER = "plr"
    DEVICE = "dev"
    SESSION = "ses"
    RUN = "run"
    EVENT = "evt"
    SAVE = "sav"
    GIFT = "gft"
    PURCHASE = "pur"
    WRONG_PIN = "wpn"
    ROOM = "rom"
