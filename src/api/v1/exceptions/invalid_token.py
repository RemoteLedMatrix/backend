from starlette import status

from src.api.v1.exceptions.api import APIError


class InvalidTokenError(APIError):
    """
    Raised when a refresh token is invalid, expired or already used.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_401_UNAUTHORIZED

    @classmethod
    def default_message(cls) -> str:
        return "Invalid token"
