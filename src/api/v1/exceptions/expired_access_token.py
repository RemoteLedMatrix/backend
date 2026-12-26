from starlette import status

from src.api.v1.exceptions.api import APIError


class ExpiredAccessTokenError(APIError):
    """
    Raised when an access token has expired and should be refreshed.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_401_UNAUTHORIZED

    @classmethod
    def default_message(cls) -> str:
        return "Access token expired"
