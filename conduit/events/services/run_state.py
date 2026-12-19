from enum import StrEnum


class RunState(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    ABANDONED = "abandoned"
    PLAYING = "playing"
