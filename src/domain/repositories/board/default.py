from uuid import UUID, uuid7

from sqlalchemy import select, update, delete, func

from src.domain.models.sql import Board
from src.domain.repositories.board.abstract import AbstractBoardRepository
from src.domain.repositories.sql import SQLRepository


class DefaultBoardRepository(SQLRepository, AbstractBoardRepository):
    """
    Board repository backed by the SQL database.
    """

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
        )

        self.session.add(board)
        await self.session.flush()

        return board

    async def get_all(
            self,
            user_id: UUID,
    ) -> list[Board]:
        return list(
            await self.session.scalars(
                select(Board)
                .where(Board.user_id == user_id)
                .order_by(Board.created_at)
            )
        )

    async def get(
            self,
            user_id: UUID,
            board_id: UUID,
            *,
            lock: bool = False,
    ) -> Board | None:
        statement = (
            select(Board)
            .where(
                Board.id == board_id,
                Board.user_id == user_id,
            )
        )

        if lock:
            statement = statement.with_for_update().execution_options(populate_existing=True)

        return await self.session.scalar(statement)

    async def get_by_token(
            self,
            board_id: UUID,
            token_hash: bytes,
    ) -> Board | None:
        return await self.session.scalar(
            select(Board)
            .where(
                Board.id == board_id,
                Board.token_hash == token_hash,
            )
        )

    async def delete(
            self,
            user_id: UUID,
            board_id: UUID,
    ) -> bool:
        deleted_id: UUID | None = await self.session.scalar(
            delete(Board)
            .where(
                Board.id == board_id,
                Board.user_id == user_id,
            )
            .returning(Board.id)
        )

        return deleted_id is not None

    async def touch(
            self,
            board_id: UUID,
    ) -> None:
        await self.session.execute(
            update(Board)
            .where(Board.id == board_id)
            .values(last_seen_at=func.now())
        )

    async def mark_pattern_updated(
            self,
            board_id: UUID,
    ) -> None:
        await self.session.execute(
            update(Board)
            .where(Board.id == board_id)
            .values(pattern_updated_at=func.now())
        )

    async def mark_pattern_deleted(
            self,
            board_id: UUID,
    ) -> None:
        await self.session.execute(
            update(Board)
            .where(Board.id == board_id)
            .values(pattern_updated_at=None)
        )
