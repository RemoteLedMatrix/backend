from datetime import timedelta
from typing import Any
from uuid import uuid7

import pytest
from httpx import AsyncClient, Response

from src.domain.security.token_service.default import DefaultTokenService
from tests.conftest import PASSWORD, Headers
from tests.memory.user_repository import MemoryUserRepository

EMAIL: str = "user@example.com"


async def login(client: AsyncClient) -> str:
    response: Response = await client.post("/users/login", json={"email": EMAIL, "password": PASSWORD})
    assert response.status_code == 200

    return response.json()["refresh_token"]


async def refresh(client: AsyncClient, refresh_token: str) -> Response:
    return await client.post("/users/refresh", json={"refresh_token": refresh_token})


async def me(client: AsyncClient, access_token: str) -> Response:
    return await client.get("/users/me", headers={"Authorization": f"Bearer {access_token}"})


async def test_register_returns_working_tokens(client: AsyncClient) -> None:
    response: Response = await client.post("/users/register", json={"email": "User@Example.com", "password": PASSWORD})
    assert response.status_code == 201

    current_user: Response = await me(client, response.json()["access_token"])
    assert current_user.status_code == 200
    assert current_user.json()["email"] == EMAIL

    assert (await refresh(client, response.json()["refresh_token"])).status_code == 200


async def test_register_rejects_taken_email(client: AsyncClient, user: Headers) -> None:
    response: Response = await client.post("/users/register", json={"email": EMAIL.upper(), "password": PASSWORD})

    assert response.status_code == 409


@pytest.mark.parametrize(
    "body",
    (
        {"email": "not an email", "password": PASSWORD},
        {"email": EMAIL, "password": "short"},
        {"email": EMAIL, "password": PASSWORD, "is_admin": True},
    ),
)
async def test_register_rejects_invalid_body(
        client: AsyncClient,
        user_repository: MemoryUserRepository,
        body: dict[str, Any],
) -> None:
    response: Response = await client.post("/users/register", json=body)

    assert response.status_code == 422
    assert not user_repository.users


async def test_login_returns_working_tokens(client: AsyncClient, user: Headers) -> None:
    response: Response = await client.post("/users/login", json={"email": f" {EMAIL.upper()} ", "password": PASSWORD})

    assert response.status_code == 200
    assert (await me(client, response.json()["access_token"])).status_code == 200


async def test_login_does_not_reveal_whether_email_exists(client: AsyncClient, user: Headers) -> None:
    wrong_password: Response = await client.post("/users/login", json={"email": EMAIL, "password": "wrong password"})
    unknown_email: Response = await client.post("/users/login", json={"email": "no@example.com", "password": PASSWORD})

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


async def test_refresh_rotates_the_token(client: AsyncClient, user: Headers) -> None:
    old: str = await login(client)

    rotated: Response = await refresh(client, old)
    assert rotated.status_code == 200

    assert (await refresh(client, old)).status_code == 401
    assert (await refresh(client, rotated.json()["refresh_token"])).status_code == 200


async def test_refresh_token_reuse_revokes_all_sessions(
        client: AsyncClient,
        user: Headers,
        stranger: Headers,
        user_repository: MemoryUserRepository,
) -> None:
    stolen: str = await login(client)
    other_session: str = await login(client)
    rotated: str = (await refresh(client, stolen)).json()["refresh_token"]

    for token in user_repository.refresh_tokens.values():
        if token.used_at is not None:
            token.used_at -= timedelta(seconds=11)

    for refresh_token in (stolen, rotated, other_session):
        assert (await refresh(client, refresh_token)).status_code == 401

    assert len(user_repository.refresh_tokens) == 1


async def test_refresh_rejects_expired_token(
        client: AsyncClient,
        user: Headers,
        user_repository: MemoryUserRepository,
) -> None:
    refresh_token: str = await login(client)

    for token in user_repository.refresh_tokens.values():
        token.expires_at -= timedelta(days=31)

    assert (await refresh(client, refresh_token)).status_code == 401


async def test_logout_revokes_the_token(client: AsyncClient, user: Headers) -> None:
    refresh_token: str = await login(client)

    for _ in range(2):
        response: Response = await client.post("/users/logout", json={"refresh_token": refresh_token})
        assert response.status_code == 204

    assert (await refresh(client, refresh_token)).status_code == 401


async def test_me_requires_valid_access_token(client: AsyncClient) -> None:
    expired: str = DefaultTokenService(access_token_expire=-1).create_access_token(uuid7())
    unknown_user: str = DefaultTokenService().create_access_token(uuid7())

    assert (await client.get("/users/me")).status_code == 401

    for token in ("garbage", expired, unknown_user):
        assert (await me(client, token)).status_code == 401
