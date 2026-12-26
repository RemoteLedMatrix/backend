import logging

import pytest
from httpx import AsyncClient, Response

from src.api.logger import HealthCheckFilter
from tests.memory.fs import MemoryFS


@pytest.mark.parametrize(("origin", "allowed"), (("http://web.test", True), ("http://evil.test", False)))
async def test_cors(client: AsyncClient, origin: str, allowed: bool) -> None:
    response: Response = await client.options(
        "/boards",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization",
        },
    )

    assert response.headers.get("Access-Control-Allow-Origin") == (origin if allowed else None)


async def test_unexpected_error_hides_details(
        client: AsyncClient,
        fs: MemoryFS,
        monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def ping() -> bool:
        raise RuntimeError("secret details")

    monkeypatch.setattr(fs, "ping", ping)

    response: Response = await client.get("/health")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}


@pytest.mark.parametrize(
    ("path", "status_code", "logged"),
    (
        ("/api/v1/health", 200, False),
        ("/api/v1/health", 503, True),
        ("/api/v1/boards", 200, True),
    ),
)
def test_access_log_hides_only_successful_health_checks(path: str, status_code: int, logged: bool) -> None:
    record: logging.LogRecord = logging.makeLogRecord({"args": ("127.0.0.1:1", "GET", path, "1.1", status_code)})

    assert HealthCheckFilter().filter(record) is logged
