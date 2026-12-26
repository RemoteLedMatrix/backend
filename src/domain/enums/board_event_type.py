from enum import StrEnum


class BoardEventType(StrEnum):
    """
    Enum of events a board can be notified about.
    """

    PATTERN_CHANGED = "pattern_changed"
    """
    Pattern was set or deleted, the board should request it again.
    """

    BOARD_DELETED = "board_deleted"
    """
    Board was deleted, it should erase its credentials.
    """
