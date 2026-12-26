from starlette import status

from src.api.v1.exceptions.api import APIError


class InvalidAPIKeyError(APIError):
    """
    Raised when an API key is missing or wrong.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_401_UNAUTHORIZED

    @classmethod
    def default_message(cls) -> str:
        return "Invalid API key"
