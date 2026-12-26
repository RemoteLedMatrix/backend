from starlette import status

from src.api.v1.exceptions.api import APIError


class InvalidCredentialsError(APIError):
    """
    Raised when a user's email or password is wrong.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_401_UNAUTHORIZED

    @classmethod
    def default_message(cls) -> str:
        return "Invalid credentials"
