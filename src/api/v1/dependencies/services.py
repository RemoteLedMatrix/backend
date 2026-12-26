from starlette.requests import Request

from src.domain.security.password_hasher.abstract import AbstractPasswordHasher
from src.domain.security.token_service.abstract import AbstractTokenService
from src.domain.validators.pattern.abstract import AbstractPatternValidator


async def token_service_dependency(
        request: Request,
) -> AbstractTokenService:
    """
    Token service dependency.
    """

    return request.app.state.token_service


async def password_hasher_dependency(
        request: Request,
) -> AbstractPasswordHasher:
    """
    Password hasher dependency.
    """

    return request.app.state.password_hasher


async def pattern_validator_dependency(
        request: Request,
) -> AbstractPatternValidator:
    """
    Pattern validator dependency.
    """

    return request.app.state.pattern_validator
