from starlette import status

from src.api.v1.exceptions.api import APIError


class NotFoundError(APIError):
    """
    Raised when an item does not exist or belongs to another user.
    """

    @classmethod
    def status_code(cls) -> int:
        return status.HTTP_404_NOT_FOUND

    @classmethod
    def default_message(cls) -> str:
        return "Item not found"
