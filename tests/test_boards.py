from typing import Any

import pytest
from httpx import AsyncClient, Response

from src.domain.exceptions.invalid_pattern import InvalidPatternError
from src.domain.validators.pattern.default import DefaultPatternValidator
from tests.conftest import CreateBoard, Headers
from tests.memory.broker import MemoryBroker
from tests.memory.fs import MemoryFS

PATTERN: str = "function f(x, y, context) return (x + y) % 2 == 0 end"

BOARD_ENDPOINTS: tuple[tuple[str, str, dict[str, Any] | None], ...] = (
    ("GET", "/boards/{board_id}", None),
    ("DELETE", "/boards/{board_id}", None),
    ("PUT", "/boards/{board_id}/pattern", {"code": PATTERN}),
    ("GET", "/boards/{board_id}/pattern", None),
    ("DELETE", "/boards/{board_id}/pattern", None),
)


async def set_pattern(client: AsyncClient, board_id: str, headers: Headers, code: str = PATTERN) -> Response:
    return await client.put(f"/boards/{board_id}/pattern", json={"code": code}, headers=headers)


async def test_create_returns_the_token_once(client: AsyncClient, user: Headers) -> None:
    created: Response = await client.post("/boards", json={"name": " Kitchen "}, headers=user)
    assert created.status_code == 201
    assert created.json()["token"]
    assert created.json()["board"]["name"] == "Kitchen"

    board: Response = await client.get(f"/boards/{created.json()["board"]["board_id"]}", headers=user)
    assert board.status_code == 200
    assert board.json() == created.json()["board"]


async def test_create_validates_the_name(client: AsyncClient, user: Headers) -> None:
    for body in ({}, {"name": "  "}):
        response: Response = await client.post("/boards", json=body, headers=user)
        assert response.status_code == 201
        assert response.json()["board"]["name"] is None

    assert (await client.post("/boards", json={"name": "a" * 65}, headers=user)).status_code == 422


async def test_list_contains_only_own_boards(
        client: AsyncClient,
        create_board: CreateBoard,
        user: Headers,
        stranger: Headers,
) -> None:
    own: list[str] = [(await create_board(user))[0] for _ in range(2)]
    await create_board(stranger)

    response: Response = await client.get("/boards", headers=user)

    assert response.status_code == 200
    assert [board["board_id"] for board in response.json()["boards"]] == own


@pytest.mark.parametrize(("method", "path", "body"), BOARD_ENDPOINTS)
async def test_foreign_board_is_not_found(
        client: AsyncClient,
        user: Headers,
        stranger: Headers,
        board: tuple[str, str],
        fs: MemoryFS,
        broker: MemoryBroker,
        method: str,
        path: str,
        body: dict[str, Any] | None,
) -> None:
    board_id, _ = board
    await set_pattern(client, board_id, user)

    response: Response = await client.request(method, path.format(board_id=board_id), json=body, headers=stranger)

    assert response.status_code == 404
    assert (await client.get(f"/boards/{board_id}", headers=user)).status_code == 200
    assert board_id in fs.files
    assert len(broker.events) == 1


@pytest.mark.parametrize(
    ("method", "path", "body"),
    (
        ("POST", "/boards", {}),
        ("GET", "/boards", None),
        *BOARD_ENDPOINTS,
    ),
)
async def test_requires_access_token(
        client: AsyncClient,
        board: tuple[str, str],
        method: str,
        path: str,
        body: dict[str, Any] | None,
) -> None:
    response: Response = await client.request(method, path.format(board_id=board[0]), json=body)

    assert response.status_code == 401


async def test_delete_removes_the_pattern_and_notifies_the_board(
        client: AsyncClient,
        user: Headers,
        board: tuple[str, str],
        fs: MemoryFS,
        broker: MemoryBroker,
) -> None:
    board_id, _ = board
    await set_pattern(client, board_id, user)

    assert (await client.delete(f"/boards/{board_id}", headers=user)).status_code == 204

    assert (await client.get(f"/boards/{board_id}", headers=user)).status_code == 404
    assert not fs.files
    assert broker.events[-1] == (f"boards/{board_id}/events", "board_deleted")


async def test_set_pattern_stores_it_and_notifies_the_board(
        client: AsyncClient,
        user: Headers,
        board: tuple[str, str],
        broker: MemoryBroker,
) -> None:
    board_id, _ = board

    assert (await set_pattern(client, board_id, user)).status_code == 204

    pattern: Response = await client.get(f"/boards/{board_id}/pattern", headers=user)
    assert pattern.status_code == 200
    assert pattern.json() == {"code": PATTERN}

    assert (await client.get(f"/boards/{board_id}", headers=user)).json()["pattern_updated_at"] is not None
    assert broker.events == [(f"boards/{board_id}/events", "pattern_changed")]


async def test_broker_failure_is_only_logged(
        client: AsyncClient,
        user: Headers,
        board: tuple[str, str],
        broker: MemoryBroker,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
) -> None:
    async def publish(*_: Any, **__: Any) -> None:
        raise ConnectionError

    monkeypatch.setattr(broker, "publish", publish)

    assert (await set_pattern(client, board[0], user)).status_code == 204
    assert f"Failed to publish pattern_changed to board {board[0]}" in caplog.text


@pytest.mark.parametrize(
    "code",
    (
        pytest.param("function f(x, y, context) return", id="syntax error"),
        pytest.param("g = 1", id="no f"),
        pytest.param("function f(x, y, context) return 1 end", id="not a boolean"),
        pytest.param("function f(x, y, context) while true do end end", id="infinite loop"),
        pytest.param("function f(x, y, context) return os.time() > 0 end", id="forbidden library"),
        pytest.param("local s = ('x'):rep(30000) function f(x, y, context) return true end", id="too much memory"),
    ),
)
async def test_invalid_pattern_changes_nothing(
        client: AsyncClient,
        user: Headers,
        board: tuple[str, str],
        fs: MemoryFS,
        broker: MemoryBroker,
        code: str,
) -> None:
    board_id, _ = board
    await set_pattern(client, board_id, user)

    assert (await set_pattern(client, board_id, user, code)).status_code == 422

    assert fs.files == {board_id: PATTERN.encode()}
    assert len(broker.events) == 1


async def test_repeated_empty_string_does_not_hang(client: AsyncClient, user: Headers, board: tuple[str, str]) -> None:
    code: str = """
        function f(x, y, context)
            return string.rep("", math.maxinteger) == "" and (""):rep(1e18, "") == "" and ("ab"):rep(2, "-") == "ab-ab"
        end
    """

    assert (await set_pattern(client, board[0], user, code)).status_code == 204


async def test_pattern_context(client: AsyncClient, user: Headers, board: tuple[str, str]) -> None:
    code: str = """
        function f(x, y, context)
            assert(math.type(context.elapsed_millis) == "integer")
            assert(math.type(context.unix_millis) == "integer")
            assert(context.unix_millis == 0 or context.unix_millis > 1700000000000)
            assert(x < context.display_width and y < context.display_height)
            assert(context.extra == nil or x + y > 0)
            context.extra = true
            return true
        end
    """

    assert (await set_pattern(client, board[0], user, code)).status_code == 204


async def test_pattern_error_shows_time() -> None:
    with pytest.raises(InvalidPatternError, match=r"^f\(0, 0\) at 250 ms must return a boolean$"):
        await DefaultPatternValidator().validate("function f(x, y, context) return context.elapsed_millis < 250 or 1 end")


async def test_validator_limits() -> None:
    validator: DefaultPatternValidator = DefaultPatternValidator(max_time=0.1)

    await validator.validate(PATTERN)
    await validator.validate("local s = ('x'):rep(20000) function f(x, y, context) return true end")

    with pytest.raises(InvalidPatternError, match="too slow"):
        await validator.validate("""
            local t = {("x"):rep(1000):byte(1, -1)}

            function f(x, y, context)
                for i = 1, 900 do table.insert(t, 1, 0) table.remove(t, 1) end
                return true
            end
        """)


async def test_missing_pattern_is_not_found(client: AsyncClient, user: Headers, board: tuple[str, str]) -> None:
    assert (await client.get(f"/boards/{board[0]}/pattern", headers=user)).status_code == 404


async def test_delete_pattern(
        client: AsyncClient,
        user: Headers,
        board: tuple[str, str],
        fs: MemoryFS,
        broker: MemoryBroker,
) -> None:
    board_id, _ = board
    await set_pattern(client, board_id, user)

    for _ in range(2):
        assert (await client.delete(f"/boards/{board_id}/pattern", headers=user)).status_code == 204

    assert (await client.get(f"/boards/{board_id}/pattern", headers=user)).status_code == 404
    assert not fs.files
    assert broker.events == [(f"boards/{board_id}/events", "pattern_changed")] * 2
