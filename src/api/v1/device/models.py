from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from src.api.v1.models import BaseRequestModel


class PatternURLModel(BaseModel):
    """
    API model of a pattern download URL.
    """

    url: str
    """
    Short-lived URL which does not require authorization.
    """


class VerifyBoardModel(BaseRequestModel):
    """
    API model for verifying board credentials.
    """

    board_id: UUID
    """
    Board ID.
    """

    token: Annotated[str, StringConstraints(max_length=256)]
    """
    Board token.
    """


class VerificationModel(BaseModel):
    """
    API model of a verification result.
    """

    valid: bool
    """
    Whether the board exists and the token belongs to it.
    """
