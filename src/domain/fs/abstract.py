from abc import ABC, abstractmethod


class AbstractFS(ABC):
    """
    Base class for file storages.
    """

    @abstractmethod
    async def put(self, key: str, content: str | bytes) -> None:
        """
        Save a file. Replaces an existing one.

        :param key: File key.
        :param content: File content.
        """

    @abstractmethod
    async def get(self, key: str) -> bytes | None:
        """
        Retrieve content of a file.

        :param key: File key.
        :return: File content if exists, None otherwise.
        """

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """
        Check if a file exists.

        :param key: File key.
        :return: True if exists, False otherwise.
        """

    @abstractmethod
    async def delete(self, key: str) -> None:
        """
        Delete a file. Does nothing if it does not exist.

        :param key: File key.
        """

    @abstractmethod
    async def presigned_url(self, key: str, *, expire: int) -> str:
        """
        Generate a URL for downloading a file without authorization. Does not check if the file exists.

        :param key: File key.
        :param expire: Expiration time in seconds.
        :return: Download URL.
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
