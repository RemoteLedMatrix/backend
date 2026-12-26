from starlette import status

from src.api.v1.exceptions.api import APIError


class InvalidBoardCredentialsError(APIError):
    """
    Raised when a board ID or a board token is wrong.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_401_UNAUTHORIZED

    @classmethod
    def default_message(cls) -> str:
        return "Invalid board credentials"
