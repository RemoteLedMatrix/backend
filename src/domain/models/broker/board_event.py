from src.domain.enums.board_event_type import BoardEventType
from src.domain.models.broker.base import BaseBrokerModel


class BoardEvent(BaseBrokerModel):
    """
    Message which notifies a board about an event.

    Contains no data related to the event: the board requests it from the API, so a repeated or late delivery is safe.
    """

    event: BoardEventType
    """
    Type of the event.
    """
