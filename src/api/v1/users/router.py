from asyncio import to_thread
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from starlette import status

from src.api.logger import logger
from src.api.v1.dependencies.auth import authenticated_user
from src.api.v1.dependencies.rate_limiting import sufficient_tokens
from src.api.v1.dependencies.repositories import user_repository_dependency
from src.api.v1.dependencies.services import password_hasher_dependency, token_service_dependency
from src.api.v1.exceptions.already_exists import AlreadyExistsError
from src.api.v1.exceptions.invalid_credentials import InvalidCredentialsError
from src.api.v1.exceptions.invalid_token import InvalidTokenError
from src.api.v1.models import AuthTokensModel
from src.api.v1.users.models import LoginUserModel, RefreshTokenModel, RegisterUserModel, UserModel
from src.domain.models.sql import RefreshToken, User
from src.domain.repositories.user.abstract import AbstractUserRepository
from src.domain.security.password_hasher.abstract import AbstractPasswordHasher
from src.domain.security.token_service.abstract import AbstractTokenService

users_router: APIRouter = APIRouter(prefix="/users", tags=["Users"])


async def _issue_tokens(
        user_id: UUID,
        user_repository: AbstractUserRepository,
        token_service: AbstractTokenService,
) -> AuthTokensModel:
    """
    Issue a new token pair and remove user's expired refresh tokens.

    :param user_id: User ID.
    :param user_repository: User repository instance.
    :param token_service: Token service instance.
    :return: API model of the token pair.
    """

    await user_repository.remove_refresh_tokens(user_id, expired_only=True)

    refresh_token: str = token_service.create_token()

    await user_repository.add_refresh_token(
        user_id,
        token_service.hash_token(refresh_token),
        expires_in=token_service.refresh_token_expire,
    )

    return AuthTokensModel(
        access_token=token_service.create_access_token(user_id),
        refresh_token=refresh_token,
        expires_in=token_service.access_token_expire,
    )


@users_router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=AuthTokensModel,
    dependencies=(
        sufficient_tokens(10),
    ),
    summary="Register a new user and get a pair of tokens",
)
async def register(
        register_user_model: RegisterUserModel,
        user_repository: Annotated[AbstractUserRepository, Depends(user_repository_dependency)],
        password_hasher: Annotated[AbstractPasswordHasher, Depends(password_hasher_dependency)],
        token_service: Annotated[AbstractTokenService, Depends(token_service_dependency)],
) -> AuthTokensModel:
    """
    Register a user and log them in.

    \f
    :raises AlreadyExistsError: If the email is already taken.
    """

    user: User | None = await user_repository.create(
        register_user_model.email,
        await to_thread(password_hasher.hash, register_user_model.password),
    )

    if user is None:
        raise AlreadyExistsError("User with this email already exists")

    logger.info("Registered user %s", user.id)

    return await _issue_tokens(user.id, user_repository, token_service)


@users_router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=AuthTokensModel,
    dependencies=(
        sufficient_tokens(10),
    ),
    summary="Log in and get a pair of tokens",
)
async def login(
        login_user_model: LoginUserModel,
        user_repository: Annotated[AbstractUserRepository, Depends(user_repository_dependency)],
        password_hasher: Annotated[AbstractPasswordHasher, Depends(password_hasher_dependency)],
        token_service: Annotated[AbstractTokenService, Depends(token_service_dependency)],
) -> AuthTokensModel:
    """
    Log in using email and password.

    \f
    A password is verified even if the email does not exist, so the response time does not reveal it.

    :raises InvalidCredentialsError: If the email does not exist or the password is wrong.
    """

    user: User | None = await user_repository.get_by_email(login_user_model.email)

    if user is None:
        await to_thread(password_hasher.verify_dummy, login_user_model.password)
        raise InvalidCredentialsError("Invalid email or password")

    if not await to_thread(password_hasher.verify, login_user_model.password, user.password_hash):
        raise InvalidCredentialsError("Invalid email or password")

    if password_hasher.needs_rehash(user.password_hash):
        await user_repository.set_password_hash(
            user.id,
            await to_thread(password_hasher.hash, login_user_model.password),
        )

    return await _issue_tokens(user.id, user_repository, token_service)


@users_router.post(
    "/refresh",
    status_code=status.HTTP_200_OK,
    response_model=AuthTokensModel,
    dependencies=(
        sufficient_tokens(10),
    ),
    summary="Exchange a refresh token for a new pair of tokens",
)
async def refresh(
        refresh_token_model: RefreshTokenModel,
        user_repository: Annotated[AbstractUserRepository, Depends(user_repository_dependency)],
        token_service: Annotated[AbstractTokenService, Depends(token_service_dependency)],
) -> AuthTokensModel:
    """
    Exchange a refresh token for a new token pair. Every refresh token can only be used once.

    Reusing a token later than a few seconds after its first use is treated as theft and revokes
    all user's sessions.

    \f
    Reuse within the grace period is most likely caused by parallel requests of the same client, so it is only
    rejected. The revocation is kept despite the raised error, because the session is committed on API errors.

    :raises InvalidTokenError: If the refresh token is invalid, expired or already used.
    """

    token_hash: bytes = token_service.hash_token(refresh_token_model.refresh_token)
    user_id: UUID | None = await user_repository.consume_refresh_token(token_hash)

    if user_id is None:
        reused: RefreshToken | None = await user_repository.get_reused_refresh_token(
            token_hash,
            reuse_grace=token_service.refresh_token_reuse_grace,
        )

        if reused is not None:
            await user_repository.remove_refresh_tokens(reused.user_id)
            logger.warning("Revoked all sessions of user %s: refresh token reused", reused.user_id)

        raise InvalidTokenError("Invalid refresh token")

    return await _issue_tokens(user_id, user_repository, token_service)


@users_router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=(
        sufficient_tokens(2.5),
    ),
    summary="Revoke a refresh token",
)
async def logout(
        refresh_token_model: RefreshTokenModel,
        user_repository: Annotated[AbstractUserRepository, Depends(user_repository_dependency)],
        token_service: Annotated[AbstractTokenService, Depends(token_service_dependency)],
) -> None:
    """
    Revoke a refresh token. Succeeds even if the token is already revoked.

    \f
    The token is removed rather than marked as used, so a retried logout is not mistaken for token reuse.
    """

    await user_repository.remove_refresh_token(
        token_service.hash_token(refresh_token_model.refresh_token),
    )


@users_router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=UserModel,
    dependencies=(
        sufficient_tokens(2.5),
    ),
    summary="Get the current user",
)
async def get_me(
        user: Annotated[User, Depends(authenticated_user)],
) -> UserModel:
    """
    Get the current user.
    """

    return UserModel.from_sql_model(user)
