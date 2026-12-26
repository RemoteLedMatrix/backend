from typing import Annotated, AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

from config import Config
from src.api.v1.exceptions.api import APIError
from src.domain.broker.abstract import AbstractBroker
from src.domain.fs.abstract import AbstractFS
from src.domain.ks.abstract import AbstractKS
from src.domain.sql.abstract import AbstractSQL


async def config_dependency(
        request: Request,
) -> Config:
    """
    Config dependency.
    """

    return request.app.state.config


async def sql_dependency(
        request: Request,
) -> AbstractSQL:
    """
    SQL dependency.
    """

    return request.app.state.sql


async def sql_session_dependency(
        sql: Annotated[AbstractSQL, Depends(sql_dependency)],
) -> AsyncGenerator[AsyncSession, None]:
    """
    Database session dependency. One session, and therefore one transaction, is shared by the whole request.

    Commits on success and on API errors, rolls back on any other exception.

    :param sql: SQL dependency.
    :return: Async generator which yields the session.
    """

    async with sql.session() as session:
        try:
            yield session
        except APIError:
            await session.commit()
            raise
        else:
            await session.commit()


async def fs_dependency(
        request: Request,
) -> AbstractFS:
    """
    File storage dependency.
    """

    return request.app.state.fs


async def broker_dependency(
        request: Request,
) -> AbstractBroker:
    """
    Broker dependency.
    """

    return request.app.state.broker


async def ks_dependency(
        request: Request,
) -> AbstractKS:
    """
    Key storage dependency.
    """

    return request.app.state.ks
