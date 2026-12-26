from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

from src.api.v1.dependencies.infrastructure import sql_session_dependency
from src.domain.repositories.board.abstract import AbstractBoardRepository
from src.domain.repositories.board.default import DefaultBoardRepository
from src.domain.repositories.token_bucket.abstract import AbstractTokenBucketRepository
from src.domain.repositories.user.abstract import AbstractUserRepository
from src.domain.repositories.user.default import DefaultUserRepository


async def user_repository_dependency(
        session: Annotated[AsyncSession, Depends(sql_session_dependency, scope="function")],
) -> AbstractUserRepository:
    """
    User repository dependency.

    The session has a function scope: it is committed before the response is sent and before background tasks run.
    """

    return DefaultUserRepository(session)


async def board_repository_dependency(
        session: Annotated[AsyncSession, Depends(sql_session_dependency, scope="function")],
) -> AbstractBoardRepository:
    """
    Board repository dependency.

    The session has a function scope: it is committed before the response is sent and before background tasks run,
    so a board notified by a background task always sees the new state.
    """

    return DefaultBoardRepository(session)


async def token_bucket_repository_dependency(
        request: Request,
) -> AbstractTokenBucketRepository:
    """
    Token bucket repository dependency.
    """

    return request.app.state.token_bucket_repository
