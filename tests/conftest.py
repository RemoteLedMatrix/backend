from os import environ

environ.update(
    API_KEY="test-api-key-test-api-key-test-api-key",
    JWT_KEY="test-jwt-key-test-jwt-key-test-jwt-key",
    JWT_ALGORITHM="HS256",
    ACCESS_TOKEN_EXPIRE="900",
    REFRESH_TOKEN_EXPIRE="2592000",
    REFRESH_TOKEN_REUSE_GRACE="10",
    CORS_ORIGINS='["http://web.test"]',
    SQL_URI="postgresql+psycopg://test:test@sql.invalid/test",
    KS_URI="redis://ks.invalid",
    TOKEN_BUCKET_CAPACITY="30",
)

from typing import AsyncGenerator, Awaitable, Callable, Iterator

import pytest
# noinspection PyPackageRequirements
from argon2 import PasswordHasher
from httpx import ASGITransport, AsyncClient, Response

from config import config
from main import app
from src.api.v1.dependencies.infrastructure import (
    broker_dependency,
    config_dependency,
    fs_dependency,
    ks_dependency,
    sql_dependency,
)
from src.api.v1.dependencies.repositories import (
    board_repository_dependency,
    token_bucket_repository_dependency,
    user_repository_dependency,
)
from src.api.v1.dependencies.services import (
    password_hasher_dependency,
    pattern_validator_dependency,
    token_service_dependency,
)
from src.domain.security.password_hasher.default import DefaultPasswordHasher
from src.domain.security.token_service.default import DefaultTokenService
from src.domain.validators.pattern.default import DefaultPatternValidator
from tests.memory.board_repository import MemoryBoardRepository
from tests.memory.broker import MemoryBroker
from tests.memory.fs import MemoryFS
from tests.memory.pingable import Pingable
from tests.memory.token_bucket_repository import MemoryTokenBucketRepository
from tests.memory.user_repository import MemoryUserRepository

type Headers = dict[str, str]

type SignUp = Callable[[str], Awaitable[Headers]]

type CreateBoard = Callable[[Headers], Awaitable[tuple[str, str]]]

PASSWORD: str = "correct password"


@pytest.fixture
def sql() -> Pingable:
    return Pingable()


@pytest.fixture
def ks() -> Pingable:
    return Pingable()


@pytest.fixture
def fs() -> MemoryFS:
    return MemoryFS()


@pytest.fixture
def broker() -> MemoryBroker:
    return MemoryBroker()


@pytest.fixture
def user_repository() -> MemoryUserRepository:
    return MemoryUserRepository()


@pytest.fixture
def board_repository() -> MemoryBoardRepository:
    return MemoryBoardRepository()


@pytest.fixture
def token_bucket_repository() -> MemoryTokenBucketRepository:
    return MemoryTokenBucketRepository()


@pytest.fixture(autouse=True)
def overrides(
        sql: Pingable,
        ks: Pingable,
        fs: MemoryFS,
        broker: MemoryBroker,
        user_repository: MemoryUserRepository,
        board_repository: MemoryBoardRepository,
        token_bucket_repository: MemoryTokenBucketRepository,
) -> Iterator[None]:
    token_service = DefaultTokenService()
    pattern_validator = DefaultPatternValidator()
    password_hasher = DefaultPasswordHasher(hasher=PasswordHasher(time_cost=1, memory_cost=8, parallelism=1))

    app.dependency_overrides = {
        config_dependency: lambda: config,
        sql_dependency: lambda: sql,
        ks_dependency: lambda: ks,
        fs_dependency: lambda: fs,
        broker_dependency: lambda: broker,
        user_repository_dependency: lambda: user_repository,
        board_repository_dependency: lambda: board_repository,
        token_bucket_repository_dependency: lambda: token_bucket_repository,
        token_service_dependency: lambda: token_service,
        password_hasher_dependency: lambda: password_hasher,
        pattern_validator_dependency: lambda: pattern_validator,
    }

    yield

    app.dependency_overrides = {}


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(
            transport=ASGITransport(app, raise_app_exceptions=False),
            base_url="http://api.test/api/v1",
    ) as client:
        yield client


@pytest.fixture
def sign_up(client: AsyncClient) -> SignUp:
    async def _sign_up(email: str) -> Headers:
        response: Response = await client.post("/users/register", json={"email": email, "password": PASSWORD})
        assert response.status_code == 201

        return {"Authorization": f"Bearer {response.json()["access_token"]}"}

    return _sign_up


@pytest.fixture
async def user(sign_up: SignUp) -> Headers:
    return await sign_up("user@example.com")


@pytest.fixture
async def stranger(sign_up: SignUp) -> Headers:
    return await sign_up("stranger@example.com")


@pytest.fixture
def create_board(client: AsyncClient) -> CreateBoard:
    async def _create_board(headers: Headers) -> tuple[str, str]:
        response: Response = await client.post("/boards", json={}, headers=headers)
        assert response.status_code == 201

        return response.json()["board"]["board_id"], response.json()["token"]

    return _create_board


@pytest.fixture
async def board(create_board: CreateBoard, user: Headers) -> tuple[str, str]:
    return await create_board(user)
