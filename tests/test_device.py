from uuid import uuid7

import pytest
from httpx import AsyncClient, Response

from config import config
from tests.conftest import Headers

PATTERN: str = "function f(x, y, context) return true end"


async def test_get_pattern_returns_its_url(client: AsyncClient, user: Headers, board: tuple[str, str]) -> None:
    board_id, _ = board
    await client.put(f"/boards/{board_id}/pattern", json={"code": PATTERN}, headers=user)
    assert (await client.get(f"/boards/{board_id}", headers=user)).json()["last_seen_at"] is None

    response: Response = await client.get("/device/pattern", auth=board)

    assert response.status_code == 200
    assert board_id in response.json()["url"]
    assert (await client.get(f"/boards/{board_id}", headers=user)).json()["last_seen_at"] is not None


async def test_get_pattern_without_a_pattern(client: AsyncClient, board: tuple[str, str]) -> None:
    response: Response = await client.get("/device/pattern", auth=board)

    assert response.status_code == 204
    assert not response.content


async def test_get_pattern_requires_board_credentials(
        client: AsyncClient,
        user: Headers,
        board: tuple[str, str],
) -> None:
    board_id, token = board

    assert (await client.get("/device/pattern")).status_code == 401

    for auth in (("not a uuid", token), (board_id, "wrong token"), (str(uuid7()), token)):
        assert (await client.get("/device/pattern", auth=auth)).status_code == 401

    await client.delete(f"/boards/{board_id}", headers=user)
    assert (await client.get("/device/pattern", auth=board)).status_code == 401


async def test_verify(client: AsyncClient, board: tuple[str, str]) -> None:
    board_id, token = board

    for presented, valid in ((token, True), ("wrong token", False)):
        response: Response = await client.post(
            "/device/verify",
            json={"board_id": board_id, "token": presented},
            headers={"X-API-Key": config.api_key.get_secret_value()},
        )
        assert response.status_code == 200
        assert response.json() == {"valid": valid}


@pytest.mark.parametrize("headers", ({}, {"X-API-Key": "wrong key"}))
async def test_verify_requires_api_key(client: AsyncClient, board: tuple[str, str], headers: Headers) -> None:
    board_id, token = board

    response: Response = await client.post(
        "/device/verify",
        json={"board_id": board_id, "token": token},
        headers=headers,
    )

    assert response.status_code == 401
