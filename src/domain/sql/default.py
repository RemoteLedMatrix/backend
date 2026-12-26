from asyncio import timeout
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Self

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine, async_sessionmaker, create_async_engine

from src.domain.sql.abstract import AbstractSQL


class DefaultSQL(AbstractSQL):
    """
    PostgreSQL database with a connection pool.
    """

    def __init__(
            self,
            *,
            engine: AsyncEngine,
            session_maker: async_sessionmaker[AsyncSession],
            ping_timeout: float | None = None,
    ) -> None:
        """
        Initialize the database.

        :param engine: SQLAlchemy database engine.
        :param session_maker: SQLAlchemy session maker.
        :param ping_timeout: Timeout of the availability check in seconds, defaults to 1.
        """

        super().__init__()

        self._engine: AsyncEngine = engine
        self._session_maker: async_sessionmaker[AsyncSession] = session_maker
        self._ping_timeout: float = ping_timeout if ping_timeout is not None else 1

    @classmethod
    def from_uri(
            cls,
            uri: str,
            *,
            pool_size: int | None = None,
            max_overflow: int | None = None,
            pool_recycle: int | None = None,
            pool_timeout: int | None = None,
            connect_timeout: int | None = None,
            expire_on_commit: bool | None = None,
            ping_timeout: float | None = None,
    ) -> Self:
        """
        Create a database instance from a URI. Connects on the first query.

        Query parameters are hidden in errors, so emails and hashes do not get into logs.

        :param uri: Database URI.
        :param pool_size: Number of permanent connections, defaults to 10.
        :param max_overflow: Number of additional connections under load, defaults to 5.
        :param pool_recycle: Maximum age of a connection in seconds, defaults to 300.
        :param pool_timeout: Timeout of waiting for a free connection in seconds, defaults to 10.
        :param connect_timeout: Timeout of establishing a connection in seconds, defaults to 5.
        :param expire_on_commit: Whether to reload objects after a commit, defaults to False.
        :param ping_timeout: Timeout of the availability check in seconds, defaults to 1.
        :return: Database instance.
        """

        engine: AsyncEngine = create_async_engine(
            uri,
            hide_parameters=True,
            pool_size=pool_size if pool_size is not None else 10,
            max_overflow=max_overflow if max_overflow is not None else 5,
            pool_recycle=pool_recycle if pool_recycle is not None else 300,
            pool_timeout=pool_timeout if pool_timeout is not None else 10,
            connect_args={
                "connect_timeout": connect_timeout if connect_timeout is not None else 5,
            },
        )

        session_maker: async_sessionmaker[AsyncSession] = async_sessionmaker(
            engine,
            expire_on_commit=expire_on_commit if expire_on_commit is not None else False,
            autocommit=False,
        )

        return cls(
            engine=engine,
            session_maker=session_maker,
            ping_timeout=ping_timeout,
        )

    @property
    def engine(self) -> AsyncEngine:
        return self._engine

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession]:
        async with self._session_maker() as session:
            yield session

    async def ping(self) -> bool:
        try:
            async with timeout(self._ping_timeout):
                async with self._engine.connect() as connection:
                    await connection.execute(text("SELECT 1"))
        except (SQLAlchemyError, OSError, TimeoutError):
            return False

        return True

    async def dispose(self) -> None:
        await self._engine.dispose()
