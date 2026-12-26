# noinspection PyPackageRequirements
from argon2 import PasswordHasher
# noinspection PyPackageRequirements
from argon2.exceptions import InvalidHashError, VerificationError

from src.domain.security.password_hasher.abstract import AbstractPasswordHasher


class DefaultPasswordHasher(AbstractPasswordHasher):
    """
    Password hasher which uses Argon2.
    """

    def __init__(
            self,
            *,
            hasher: PasswordHasher | None = None,
    ) -> None:
        """
        Initialize the hasher.

        :param hasher: Argon2 hasher instance, one with recommended parameters is created if None.
        """

        self._hasher: PasswordHasher = hasher if hasher is not None else PasswordHasher()
        self._dummy_hash: str = self._hasher.hash("dummy password")

    def hash(
            self,
            password: str,
    ) -> str:
        return self._hasher.hash(password)

    def verify(
            self,
            password: str,
            password_hash: str,
    ) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        except (VerificationError, InvalidHashError):
            return False

    def needs_rehash(
            self,
            password_hash: str,
    ) -> bool:
        return self._hasher.check_needs_rehash(password_hash)

    def verify_dummy(
            self,
            password: str,
    ) -> None:
        self.verify(password, self._dummy_hash)
