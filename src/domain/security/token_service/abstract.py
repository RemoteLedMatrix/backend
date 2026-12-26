from abc import ABC, abstractmethod
from uuid import UUID


class AbstractTokenService(ABC):
    """
    Base class for token services.

    Works with two kinds of tokens: access tokens, which contain a user ID and are verified without a database,
    and random tokens, which are used as refresh and board tokens and stored as hashes.
    """

    @property
    @abstractmethod
    def access_token_expire(self) -> int:
        """
        Access token expiration time.

        :return: Expiration time in seconds.
        """

    @property
    @abstractmethod
    def refresh_token_expire(self) -> int:
        """
        Refresh token expiration time.

        :return: Expiration time in seconds.
        """

    @property
    @abstractmethod
    def refresh_token_reuse_grace(self) -> int:
        """
        Time after a refresh token is used, during which its reuse is not considered theft.

        :return: Time in seconds.
        """

    @abstractmethod
    def create_access_token(
            self,
            user_id: UUID,
    ) -> str:
        """
        Create an access token.

        :param user_id: User ID.
        :return: Access token.
        """

    @abstractmethod
    def verify_access_token(
            self,
            access_token: str,
    ) -> UUID:
        """
        Verify an access token.

        :param access_token: Access token.
        :return: User ID.
        :raises ExpiredTokenError: If the token has expired.
        :raises InvalidTokenError: If the token is invalid.
        """

    @abstractmethod
    def create_token(self) -> str:
        """
        Create a random token.

        :return: URL-safe token.
        """

    @abstractmethod
    def hash_token(
            self,
            token: str,
    ) -> bytes:
        """
        Hash a random token for storing it or searching by it.

        :param token: Random token.
        :return: SHA-256 hash of the token.
        """
