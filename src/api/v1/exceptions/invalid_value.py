from starlette import status

from src.api.v1.exceptions.api import APIError


class InvalidValueError(APIError):
    """
    Raised when a value has a correct structure, but is not acceptable.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_422_UNPROCESSABLE_CONTENT

    @classmethod
    def default_message(cls) -> str:
        return "Invalid value"
