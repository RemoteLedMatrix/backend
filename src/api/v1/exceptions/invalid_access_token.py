from starlette import status

from src.api.v1.exceptions.api import APIError


class InvalidAccessTokenError(APIError):
    """
    Raised when an access token is malformed, has a wrong signature or belongs to a deleted user.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_401_UNAUTHORIZED

    @classmethod
    def default_message(cls) -> str:
        return "Invalid access token"
