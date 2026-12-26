from abc import ABC, abstractmethod
from contextlib import AbstractAsyncContextManager

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


class AbstractSQL(ABC):
    """
    Base class for SQL databases.
    """

    @property
    @abstractmethod
    def engine(self) -> AsyncEngine:
        """
        SQLAlchemy database engine.

        :return: Engine instance.
        """

    @abstractmethod
    def session(self) -> AbstractAsyncContextManager[AsyncSession]:
        """
        Open a new database session. The caller is responsible for committing it.

        :return: Async context manager which yields the session and closes it afterwards.
        """

    @abstractmethod
    async def ping(self) -> bool:
        """
        Check if the database is available.

        :return: True if available, False otherwise.
        """

    @abstractmethod
    async def dispose(self) -> None:
        """
        Close all database connections.
        """
