from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.sql import RefreshToken, User


class AbstractUserRepository(ABC):
    """
    Base class for repositories of users and their refresh tokens.
    """

    @abstractmethod
    async def create(
            self,
            email: str,
            password_hash: str,
    ) -> User | None:
        """
        Create a new user.

        :param email: User's email in lowercase.
        :param password_hash: Hash of the user's password.
        :return: New user object, None if the email is already taken.
        """

    @abstractmethod
    async def get(
            self,
            user_id: UUID,
    ) -> User | None:
        """
        Retrieve a user by ID.

        :param user_id: User ID.
        :return: User object if exists, None otherwise.
        """

    @abstractmethod
    async def get_by_email(
            self,
            email: str,
    ) -> User | None:
        """
        Retrieve a user by email.

        :param email: User's email in lowercase.
        :return: User object if exists, None otherwise.
        """

    @abstractmethod
    async def set_password_hash(
            self,
            user_id: UUID,
            password_hash: str,
    ) -> None:
        """
        Replace the hash of a user's password.

        :param user_id: User ID.
        :param password_hash: New password hash.
        """

    @abstractmethod
    async def add_refresh_token(
            self,
            user_id: UUID,
            token_hash: bytes,
            *,
            expires_in: int,
    ) -> None:
        """
        Save a new refresh token of a user.

        :param user_id: User ID.
        :param token_hash: SHA-256 hash of the token.
        :param expires_in: Expiration time in seconds.
        """

    @abstractmethod
    async def consume_refresh_token(
            self,
            token_hash: bytes,
    ) -> UUID | None:
        """
        Mark a refresh token as used.

        Only one of parallel calls with the same token succeeds.

        :param token_hash: SHA-256 hash of the token.
        :return: ID of the token owner, None if the token is invalid, expired or already used.
        """

    @abstractmethod
    async def get_reused_refresh_token(
            self,
            token_hash: bytes,
            *,
            reuse_grace: int,
    ) -> RefreshToken | None:
        """
        Retrieve a refresh token which was used long enough ago for its reuse to be considered theft.

        :param token_hash: SHA-256 hash of the token.
        :param reuse_grace: Time in seconds after the first use, during which reuse is not considered theft.
        :return: Refresh token object, None if the token does not exist, is not used or was used recently.
        """

    @abstractmethod
    async def remove_refresh_token(
            self,
            token_hash: bytes,
    ) -> None:
        """
        Remove an unused refresh token. Used tokens are kept for reuse detection.

        :param token_hash: SHA-256 hash of the token.
        """

    @abstractmethod
    async def remove_refresh_tokens(
            self,
            user_id: UUID,
            *,
            expired_only: bool = False,
    ) -> None:
        """
        Remove refresh tokens of a user, including used ones.

        :param user_id: User ID.
        :param expired_only: Whether to keep the tokens which have not expired yet.
        """
