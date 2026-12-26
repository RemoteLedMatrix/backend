from abc import ABC, abstractmethod


class AbstractPasswordHasher(ABC):
    """
    Base class for password hashers. All methods are slow by design and should be run in a separate thread.
    """

    @abstractmethod
    def hash(
            self,
            password: str,
    ) -> str:
        """
        Hash a password with a random salt.

        :param password: Password to hash.
        :return: Hash which includes the salt and hashing parameters.
        """

    @abstractmethod
    def verify(
            self,
            password: str,
            password_hash: str,
    ) -> bool:
        """
        Check if a password matches a hash.

        :param password: Password to check.
        :param password_hash: Hash to compare with.
        :return: True if matches, False otherwise.
        """

    @abstractmethod
    def needs_rehash(
            self,
            password_hash: str,
    ) -> bool:
        """
        Check if a hash was created with outdated parameters. Unlike other methods, works instantly.

        :param password_hash: Hash to check.
        :return: True if the password should be hashed again, False otherwise.
        """

    @abstractmethod
    def verify_dummy(
            self,
            password: str,
    ) -> None:
        """
        Verify a password against a dummy hash. Takes as long as a real verification.

        :param password: Password to check.
        """
