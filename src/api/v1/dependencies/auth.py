from secrets import compare_digest
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBasic, HTTPBasicCredentials, HTTPBearer

from config import Config
from src.api.v1.dependencies.infrastructure import config_dependency
from src.api.v1.dependencies.repositories import board_repository_dependency, user_repository_dependency
from src.api.v1.dependencies.services import token_service_dependency
from src.api.v1.exceptions.api import APIError
from src.api.v1.exceptions.expired_access_token import ExpiredAccessTokenError
from src.api.v1.exceptions.invalid_access_token import InvalidAccessTokenError
from src.api.v1.exceptions.invalid_api_key import InvalidAPIKeyError
from src.api.v1.exceptions.invalid_board_credentials import InvalidBoardCredentialsError
from src.api.v1.exceptions.not_authenticated import NotAuthenticatedError
from src.domain.exceptions.expired_token import ExpiredTokenError
from src.domain.exceptions.invalid_token import InvalidTokenError
from src.domain.models.sql import Board, User
from src.domain.repositories.board.abstract import AbstractBoardRepository
from src.domain.repositories.user.abstract import AbstractUserRepository
from src.domain.security.token_service.abstract import AbstractTokenService


async def access_token_result(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
        token_service: Annotated[AbstractTokenService, Depends(token_service_dependency)],
) -> UUID | APIError:
    """
    Access token verification result dependency.

    Returns an error instead of raising it, so both required and optional authentication can be built on top of it.

    :param credentials: Bearer credentials, None if absent.
    :param token_service: Token service dependency.
    :return: User ID if the token is valid, an error to be raised otherwise.
    """

    if credentials is None:
        return NotAuthenticatedError()

    try:
        return token_service.verify_access_token(credentials.credentials)
    except ExpiredTokenError:
        return ExpiredAccessTokenError()
    except InvalidTokenError:
        return InvalidAccessTokenError()


async def authenticated_user_id(
        result: Annotated[UUID | APIError, Depends(access_token_result)],
) -> UUID:
    """
    Current user's ID dependency. Does not check that the user still exists.

    :param result: Access token verification result.
    :return: User ID.
    :raises APIError: If the access token is absent, invalid or expired.
    """

    if isinstance(result, APIError):
        raise result

    return result


async def optional_authenticated_user_id(
        result: Annotated[UUID | APIError, Depends(access_token_result)],
) -> UUID | None:
    """
    Current user's ID dependency for endpoints which do not require authentication.

    :param result: Access token verification result.
    :return: User ID, None if the access token is absent, invalid or expired.
    """

    return None if isinstance(result, APIError) else result


async def authenticated_user(
        user_id: Annotated[UUID, Depends(authenticated_user_id)],
        user_repository: Annotated[AbstractUserRepository, Depends(user_repository_dependency)],
) -> User:
    """
    Current user dependency.

    :param user_id: Current user's ID.
    :param user_repository: User repository dependency.
    :return: Database user object.
    :raises InvalidAccessTokenError: If the user no longer exists.
    """

    user: User | None = await user_repository.get(user_id)

    if user is None:
        raise InvalidAccessTokenError

    return user


async def authenticated_board(
        credentials: Annotated[HTTPBasicCredentials | None, Depends(HTTPBasic(auto_error=False))],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
        token_service: Annotated[AbstractTokenService, Depends(token_service_dependency)],
) -> Board:
    """
    Current board dependency.

    Uses HTTP Basic with the same credentials the board uses for MQTT: board ID as a username
    and board token as a password.

    :param credentials: Basic credentials, None if absent.
    :param board_repository: Board repository dependency.
    :param token_service: Token service dependency.
    :return: Database board object.
    :raises NotAuthenticatedError: If credentials are absent.
    :raises InvalidBoardCredentialsError: If the board does not exist or the token is wrong.
    """

    if credentials is None:
        raise NotAuthenticatedError

    try:
        board_id: UUID = UUID(credentials.username)
    except ValueError:
        raise InvalidBoardCredentialsError

    board: Board | None = await board_repository.get_by_token(
        board_id,
        token_service.hash_token(credentials.password),
    )

    if board is None:
        raise InvalidBoardCredentialsError

    return board


async def valid_api_key(
        api_key: Annotated[str | None, Depends(APIKeyHeader(name="X-API-Key", auto_error=False))],
        config: Annotated[Config, Depends(config_dependency)],
) -> None:
    """
    API key check dependency.

    :param api_key: Value of the X-API-Key header, None if absent.
    :param config: Config dependency.
    :raises InvalidAPIKeyError: If the API key is absent or wrong.
    """

    if api_key is None or not compare_digest(api_key.encode(), config.api_key.get_secret_value().encode()):
        raise InvalidAPIKeyError
