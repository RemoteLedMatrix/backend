from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from starlette import status
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp

from config import config
from src.api.logger import logger
from src.api.router import api_router
from src.api.v1.exceptions.api import APIError
from src.domain.broker.abstract import AbstractBroker
from src.domain.broker.factory import BrokerFactory
from src.domain.fs.abstract import AbstractFS
from src.domain.fs.default import DefaultFS
from src.domain.ks.abstract import AbstractKS
from src.domain.ks.default import DefaultKS
from src.domain.repositories.token_bucket.abstract import AbstractTokenBucketRepository
from src.domain.repositories.token_bucket.default import DefaultTokenBucketRepository
from src.domain.security.password_hasher.abstract import AbstractPasswordHasher
from src.domain.security.password_hasher.default import DefaultPasswordHasher
from src.domain.security.token_service.abstract import AbstractTokenService
from src.domain.security.token_service.default import DefaultTokenService
from src.domain.sql.abstract import AbstractSQL
from src.domain.sql.default import DefaultSQL
from src.domain.validators.pattern.abstract import AbstractPatternValidator
from src.domain.validators.pattern.default import DefaultPatternValidator


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI) -> AsyncGenerator[None]:
    """
    Create all services on startup and dispose of them on shutdown.

    :param fastapi_app: Application which stores the services in its state.
    :return: Async generator which yields once, while the application is running.
    """

    sql: AbstractSQL = DefaultSQL.from_uri(
        config.sql_uri.get_secret_value(),
    )

    fs: AbstractFS = await DefaultFS.from_uri(
        config.fs_uri,
        bucket=config.fs_bucket,
        region=config.aws_region,
        access_key_id=config.aws_access_key_id.get_secret_value() if config.aws_access_key_id is not None else None,
        secret_access_key=config.aws_secret_access_key.get_secret_value() if config.aws_secret_access_key is not None else None,
    )

    broker: AbstractBroker = await BrokerFactory.create_broker(
        config.broker_type,
        config,
    )

    ks: AbstractKS = DefaultKS.from_uri(
        config.ks_uri.get_secret_value(),
    )

    token_bucket_repository: AbstractTokenBucketRepository = DefaultTokenBucketRepository(ks)

    token_service: AbstractTokenService = DefaultTokenService()

    password_hasher: AbstractPasswordHasher = DefaultPasswordHasher()

    pattern_validator: AbstractPatternValidator = DefaultPatternValidator()

    fastapi_app.state.config = config
    fastapi_app.state.sql = sql
    fastapi_app.state.fs = fs
    fastapi_app.state.broker = broker
    fastapi_app.state.ks = ks
    fastapi_app.state.token_bucket_repository = token_bucket_repository
    fastapi_app.state.token_service = token_service
    fastapi_app.state.password_hasher = password_hasher
    fastapi_app.state.pattern_validator = pattern_validator

    try:
        yield
    finally:
        await ks.dispose()
        await broker.dispose()
        await fs.dispose()
        await sql.dispose()


def cors_middleware(
        asgi_app: ASGIApp,
) -> CORSMiddleware:
    """
    Create a middleware which allows web clients to call the API from a browser.

    Credentials are not allowed, as clients authenticate with bearer tokens instead of cookies.

    :param asgi_app: ASGI application to wrap.
    :return: CORS middleware instance.
    """

    return CORSMiddleware(
        asgi_app,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["Retry-After"],
        max_age=600,
    )


app: FastAPI = FastAPI(title=config.TITLE, lifespan=lifespan)
app.include_router(api_router)

app.add_middleware(cors_middleware)


@app.exception_handler(APIError)
async def on_api_error(
        _: Request,
        exception: APIError
) -> JSONResponse:
    """
    Handler for API errors.

    Executes when an endpoint or a dependency raises any APIError.

    :param _: API request instance, not used.
    :param exception: APIError instance.
    :return: JSON API response.
    """

    return JSONResponse(
        status_code=exception.status_code(),
        content={"detail": str(exception)},
    )


@app.exception_handler(Exception)
async def on_server_error(
        request: Request,
        exception: Exception
) -> JSONResponse:
    """
    Handler for all other errors.

    Logs a single line without a traceback: the exception is raised further, and uvicorn logs it.

    :param request: API request instance.
    :param exception: Exception instance.
    :return: JSON API response without any error details.
    """

    logger.error("Failed to handle %s %s: %r", request.method, request.url.path, exception)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"}
    )
