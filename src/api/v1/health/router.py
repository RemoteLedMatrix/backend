from asyncio import gather
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from starlette import status

from src.api.logger import logger
from src.api.v1.dependencies.infrastructure import fs_dependency, ks_dependency, sql_dependency
from src.api.v1.health.models import HealthModel, HealthStatus
from src.domain.fs.abstract import AbstractFS
from src.domain.ks.abstract import AbstractKS
from src.domain.sql.abstract import AbstractSQL

health_router: APIRouter = APIRouter(prefix="/health", tags=["Health"])


@health_router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=HealthModel,
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthModel},
    },
    summary="Health Check",
)
async def health_check(
        response: Response,
        sql: Annotated[AbstractSQL, Depends(sql_dependency)],
        fs: Annotated[AbstractFS, Depends(fs_dependency)],
        ks: Annotated[AbstractKS, Depends(ks_dependency)],
) -> HealthModel:
    """
    Check that the database, the pattern storage and the key storage are available.

    \f
    The broker is not checked, as the API stays usable without it.
    """

    sql_healthy, fs_healthy, ks_healthy = await gather(sql.ping(), fs.ping(), ks.ping())

    unavailable: list[str] = [
        name
        for name, healthy in (("SQL", sql_healthy), ("FS", fs_healthy), ("KS", ks_healthy))
        if not healthy
    ]

    if unavailable:
        logger.warning("Failed to pass health check: %s unavailable", ", ".join(unavailable))

        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthModel(status=HealthStatus.UNHEALTHY)

    return HealthModel(status=HealthStatus.HEALTHY)
