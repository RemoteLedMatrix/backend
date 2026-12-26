import pytest
from httpx import AsyncClient, Response

from config import config
from tests.conftest import Headers
from tests.memory.token_bucket_repository import MemoryTokenBucketRepository


@pytest.fixture(autouse=True)
def limit(
        user: Headers,
        stranger: Headers,
        token_bucket_repository: MemoryTokenBucketRepository,
) -> None:
    token_bucket_repository.spent.clear()
    token_bucket_repository.capacity = config.token_bucket_capacity


async def test_login_is_limited(client: AsyncClient) -> None:
    responses: list[Response] = [
        await client.post("/users/login", json={"email": "no@example.com", "password": "wrong password"})
        for _ in range(4)
    ]

    assert [response.status_code for response in responses] == [401, 401, 401, 429]
    assert responses[-1].headers["Retry-After"] == "10"


async def test_users_have_separate_buckets(client: AsyncClient, user: Headers, stranger: Headers) -> None:
    statuses: list[int] = [(await client.get("/users/me", headers=user)).status_code for _ in range(13)]

    assert statuses == [200] * 12 + [429]
    assert (await client.get("/users/me", headers=stranger)).status_code == 200


async def test_service_endpoints_are_not_limited(
        client: AsyncClient,
        token_bucket_repository: MemoryTokenBucketRepository,
) -> None:
    await client.get("/health")
    await client.post("/device/verify", json={}, headers={"X-API-Key": config.api_key.get_secret_value()})

    assert not token_bucket_repository.spent
