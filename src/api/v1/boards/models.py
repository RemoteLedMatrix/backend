from datetime import datetime
from typing import Annotated, Sequence
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from src.api.v1.models import BaseRequestModel
from src.domain.models.sql import Board
from src.domain.models.sql.board import NAME_MAX_LENGTH
from src.domain.validators.pattern.abstract import PATTERN_MAX_SIZE

BoardName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=NAME_MAX_LENGTH)]

PatternCode = Annotated[str, StringConstraints(min_length=1, max_length=PATTERN_MAX_SIZE)]


class CreateBoardModel(BaseRequestModel):
    """
    API model for creating a board.
    """

    name: BoardName | None = None
    """
    Board display name. Blank names are treated as absent.
    """


class BoardModel(BaseModel):
    """
    API model of a board.
    """

    board_id: UUID
    """
    Board ID.
    """

    name: str | None
    """
    Board display name.
    """

    created_at: datetime
    """
    Board's creation date.
    """

    last_seen_at: datetime | None
    """
    When the board last requested its pattern, None if it never has.
    """

    pattern_updated_at: datetime | None
    """
    When the current pattern was set, None if there is no pattern.
    """

    @classmethod
    def from_sql_model(
            cls,
            board: Board,
    ) -> BoardModel:
        """
        Create an API model from a database object.

        :param board: Database board object.
        :return: API model of the board.
        """

        return cls(
            board_id=board.id,
            name=board.name,
            created_at=board.created_at,
            last_seen_at=board.last_seen_at,
            pattern_updated_at=board.pattern_updated_at,
        )


class BoardCollectionModel(BaseModel):
    """
    API model of all user's boards.
    """

    boards: Sequence[BoardModel]
    """
    Boards from oldest to newest.
    """


class BoardCredentialsModel(BaseModel):
    """
    API model of a newly created board with its token.
    """

    board: BoardModel
    """
    Created board.
    """

    token: str
    """
    Board token, which cannot be retrieved later.
    """


class PatternModel(BaseRequestModel):
    """
    API model of a pattern.
    """

    code: PatternCode
    """
    Lua source code which defines function f(x, y, context).
    """
