from starlette import status

from src.api.v1.exceptions.api import APIError


class AlreadyExistsError(APIError):
    """
    Raised when an item with the same unique value already exists.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_409_CONFLICT

    @classmethod
    def default_message(cls) -> str:
        return "Item already exists"
