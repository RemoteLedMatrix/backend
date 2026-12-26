from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.models.sql import Board


class AbstractBoardRepository(ABC):
    """
    Base class for board repositories.
    """

    @abstractmethod
    async def create(
            self,
            user_id: UUID,
            token_hash: bytes,
            *,
            name: str | None = None,
    ) -> Board:
        """
        Create a new board.

        :param user_id: ID of the board owner.
        :param token_hash: SHA-256 hash of the board token.
        :param name: Board display name.
        :return: New board object.
        """

    @abstractmethod
    async def get_all(
            self,
            user_id: UUID,
    ) -> list[Board]:
        """
        Retrieve all boards of a user from oldest to newest.

        :param user_id: ID of the board owner.
        :return: List of board objects.
        """

    @abstractmethod
    async def get(
            self,
            user_id: UUID,
            board_id: UUID,
            *,
            lock: bool = False,
    ) -> Board | None:
        """
        Retrieve a board of a user.

        :param user_id: ID of the board owner.
        :param board_id: Board ID.
        :param lock: Whether to block concurrent changes of the board until the end of the transaction.
        :return: Board object, None if it does not exist or belongs to another user.
        """

    @abstractmethod
    async def get_by_token(
            self,
            board_id: UUID,
            token_hash: bytes,
    ) -> Board | None:
        """
        Retrieve a board by its credentials.

        :param board_id: Board ID.
        :param token_hash: SHA-256 hash of the board token.
        :return: Board object, None if it does not exist or the token is wrong.
        """

    @abstractmethod
    async def delete(
            self,
            user_id: UUID,
            board_id: UUID,
    ) -> bool:
        """
        Delete a board of a user.

        :param user_id: ID of the board owner.
        :param board_id: Board ID.
        :return: True if deleted, False if the board does not exist or belongs to another user.
        """

    @abstractmethod
    async def touch(
            self,
            board_id: UUID,
    ) -> None:
        """
        Update the time the board was last seen at.

        :param board_id: Board ID.
        """

    @abstractmethod
    async def mark_pattern_updated(
            self,
            board_id: UUID,
    ) -> None:
        """
        Update the time the pattern was set at.

        :param board_id: Board ID.
        """

    @abstractmethod
    async def mark_pattern_deleted(
            self,
            board_id: UUID,
    ) -> None:
        """
        Clear the time the pattern was set at, which means that the board has no pattern.

        :param board_id: Board ID.
        """
