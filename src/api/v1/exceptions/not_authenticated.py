from starlette import status

from src.api.v1.exceptions.api import APIError


class NotAuthenticatedError(APIError):
    """
    Raised when a request has no credentials.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_401_UNAUTHORIZED

    @classmethod
    def default_message(cls) -> str:
        return "Not authenticated"
