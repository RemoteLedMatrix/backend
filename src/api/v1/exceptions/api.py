from starlette import status


class APIError(Exception):
    """
    Base error class for all API exceptions.

    Converted to a JSON response with the given status code. The database session is still committed, so any checks
    must be made before writing data which should not be kept.
    """

    def __init__(
            self,
            message: str | None = None,
    ) -> None:
        """
        Initialize the error.

        :param message: Error message for the client, defaults to the default message of the class.
        """

        super().__init__(message if message is not None else self.default_message())

    @classmethod
    def status_code(cls) -> int:
        """
        HTTP status code of the response.

        :return: HTTP status code.
        """

        return status.HTTP_400_BAD_REQUEST

    @classmethod
    def default_message(cls) -> str:
        """
        Message which is used if none is provided.

        :return: Default error message.
        """

        return "Bad request"
