import pytest
from httpx import AsyncClient, Response


async def test_healthy(client: AsyncClient) -> None:
    response: Response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


@pytest.mark.parametrize("service", ("sql", "fs", "ks"))
async def test_unhealthy_when_a_service_is_down(
        client: AsyncClient,
        request: pytest.FixtureRequest,
        service: str,
) -> None:
    request.getfixturevalue(service).healthy = False

    response: Response = await client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy"}
