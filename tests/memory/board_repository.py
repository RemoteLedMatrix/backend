from datetime import UTC, datetime
from uuid import UUID, uuid7

from src.domain.models.sql import Board
from src.domain.repositories.board.abstract import AbstractBoardRepository


class MemoryBoardRepository(AbstractBoardRepository):
    def __init__(self) -> None:
        self.boards: dict[UUID, Board] = {}

    async def create(
            self,
            user_id: UUID,
            token_hash: bytes,
            *,
            name: str | None = None,
    ) -> Board:
        board: Board = Board(
            id=uuid7(),
            user_id=user_id,
            name=name,
            token_hash=token_hash,
            created_at=datetime.now(UTC),
        )
        self.boards[board.id] = board

        return board

    async def get_all(
            self,
            user_id: UUID,
    ) -> list[Board]:
        return [board for board in self.boards.values() if board.user_id == user_id]

    async def get(
            self,
            user_id: UUID,
            board_id: UUID,
            *,
            lock: bool = False,
    ) -> Board | None:
        board: Board | None = self.boards.get(board_id)

        return board if board is not None and board.user_id == user_id else None

    async def get_by_token(
            self,
            board_id: UUID,
            token_hash: bytes,
    ) -> Board | None:
        board: Board | None = self.boards.get(board_id)

        return board if board is not None and board.token_hash == token_hash else None

    async def delete(
            self,
            user_id: UUID,
            board_id: UUID,
    ) -> bool:
        if await self.get(user_id, board_id) is None:
            return False

        del self.boards[board_id]

        return True

    async def touch(
            self,
            board_id: UUID,
    ) -> None:
        self.boards[board_id].last_seen_at = datetime.now(UTC)

    async def mark_pattern_updated(
            self,
            board_id: UUID,
    ) -> None:
        self.boards[board_id].pattern_updated_at = datetime.now(UTC)

    async def mark_pattern_deleted(
            self,
            board_id: UUID,
    ) -> None:
        self.boards[board_id].pattern_updated_at = None
