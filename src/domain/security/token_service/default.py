from datetime import datetime, timedelta, UTC
from hashlib import sha256
from secrets import token_urlsafe
from typing import Any
from uuid import UUID

from jwt import encode, decode, ExpiredSignatureError, PyJWTError

from config import config
from src.domain.exceptions.expired_token import ExpiredTokenError
from src.domain.exceptions.invalid_token import InvalidTokenError
from src.domain.security.token_service.abstract import AbstractTokenService


class DefaultTokenService(AbstractTokenService):
    """
    Token service which uses JWT for access tokens.
    """

    def __init__(
            self,
            *,
            jwt_key: str | None = None,
            jwt_algorithm: str | None = None,
            access_token_expire: int | None = None,
            refresh_token_expire: int | None = None,
            refresh_token_reuse_grace: int | None = None,
    ) -> None:
        """
        Initialize the service. All parameters default to config values.

        :param jwt_key: JWT key for signing access tokens.
        :param jwt_algorithm: JWT algorithm for signing access tokens.
        :param access_token_expire: Access token expiration time in seconds.
        :param refresh_token_expire: Refresh token expiration time in seconds.
        :param refresh_token_reuse_grace: Time in seconds during which reuse of a refresh token is not considered theft.
        """

        self._jwt_key: str = jwt_key if jwt_key is not None else config.jwt_key.get_secret_value()
        self._jwt_algorithm: str = jwt_algorithm if jwt_algorithm is not None else config.jwt_algorithm
        self._access_token_expire: int = access_token_expire if access_token_expire is not None else config.access_token_expire
        self._refresh_token_expire: int = refresh_token_expire if refresh_token_expire is not None else config.refresh_token_expire
        self._refresh_token_reuse_grace: int = (
            refresh_token_reuse_grace if refresh_token_reuse_grace is not None else config.refresh_token_reuse_grace
        )

    @property
    def access_token_expire(self) -> int:
        return self._access_token_expire

    @property
    def refresh_token_expire(self) -> int:
        return self._refresh_token_expire

    @property
    def refresh_token_reuse_grace(self) -> int:
        return self._refresh_token_reuse_grace

    def create_access_token(
            self,
            user_id: UUID,
    ) -> str:
        now: datetime = datetime.now(UTC)

        return encode(
            {
                "sub": str(user_id),
                "iat": now,
                "exp": now + timedelta(seconds=self._access_token_expire),
            },
            self._jwt_key,
            self._jwt_algorithm,
        )

    def verify_access_token(
            self,
            access_token: str,
    ) -> UUID:
        try:
            payload: dict[str, Any] = decode(
                access_token,
                self._jwt_key,
                (self._jwt_algorithm,),
                options={
                    "require": ["exp", "sub"],
                },
            )
        except ExpiredSignatureError:
            raise ExpiredTokenError
        except PyJWTError:
            raise InvalidTokenError

        try:
            return UUID(payload["sub"])
        except (TypeError, ValueError):
            raise InvalidTokenError

    def create_token(self) -> str:
        return token_urlsafe(32)

    def hash_token(
            self,
            token: str,
    ) -> bytes:
        return sha256(token.encode()).digest()
