from abc import ABC, abstractmethod
from typing import Any

# noinspection PyPackageRequirements
from redis.asyncio import Redis


class AbstractKS(ABC):
    """
    Base class for key storages. Stores any JSON-serializable values.
    """

    @property
    @abstractmethod
    def connection(self) -> Redis:
        """
        Redis connection for operations which are not covered by this class, such as scripts.

        :return: Redis connection instance.
        """

    @abstractmethod
    def key(
            self,
            *args: str,
            exact: bool = False,
    ) -> str:
        """
        Generate a key using a sequence of args.

        :param args: Parts of the key.
        :param exact: Whether to omit the namespace prefix.
        :return: Generated key.
        """

    @abstractmethod
    async def set(
            self,
            key: str,
            value: Any,
            *,
            expire: int | None = None,
            exact_key: bool = False,
    ) -> None:
        """
        Set a value by key.

        :param key: Key without the namespace prefix.
        :param value: JSON-serializable value.
        :param expire: Expiration time in seconds, defaults to one hour.
        :param exact_key: Whether the key should be used without the namespace prefix.
        """

    @abstractmethod
    async def get(
            self,
            key: str,
            *,
            exact_key: bool = False,
    ) -> Any:
        """
        Retrieve a value by key.

        :param key: Key without the namespace prefix.
        :param exact_key: Whether the key should be used without the namespace prefix.
        :return: Value if exists, None otherwise.
        """

    @abstractmethod
    async def exists(
            self,
            key: str,
            *,
            exact_key: bool = False,
    ) -> bool:
        """
        Check if a key exists.

        :param key: Key without the namespace prefix.
        :param exact_key: Whether the key should be used without the namespace prefix.
        :return: True if exists, False otherwise.
        """

    @abstractmethod
    async def remove(
            self,
            key: str,
            *,
            exact_key: bool = False,
    ) -> None:
        """
        Remove a value by key. Does nothing if it does not exist.

        :param key: Key without the namespace prefix.
        :param exact_key: Whether the key should be used without the namespace prefix.
        """

    @abstractmethod
    async def ping(self) -> bool:
        """
        Check if the storage is available.

        :return: True if available, False otherwise.
        """

    @abstractmethod
    async def dispose(self) -> None:
        """
        Close the storage connection.
        """
