from src.domain.exceptions.invalid_token import InvalidTokenError


class ExpiredTokenError(InvalidTokenError):
    """
    Raised when an access token is valid, but has expired.
    """
