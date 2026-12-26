from datetime import datetime
from typing import TYPE_CHECKING, Final
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, LargeBinary, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.models.sql.base import BaseSQLModel

if TYPE_CHECKING:
    from src.domain.models.sql.user import User

NAME_MAX_LENGTH: Final[int] = 64


class Board(BaseSQLModel):
    """
    Database board object.
    """

    __tablename__ = "boards"

    __table_args__ = (
        CheckConstraint("octet_length(token_hash) = 32", name="token_hash_length"),
        CheckConstraint("name <> ''", name="name_not_empty"),
        CheckConstraint("name = btrim(name)", name="name_trimmed"),
        CheckConstraint("last_seen_at IS NULL OR last_seen_at >= created_at", name="seen_after_created"),
        CheckConstraint("pattern_updated_at IS NULL OR pattern_updated_at >= created_at", name="pattern_after_created"),
    )

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
    )
    """
    UUID.
    """

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    """
    ID of the board owner.
    """

    name: Mapped[str | None] = mapped_column(
        String(NAME_MAX_LENGTH),
    )
    """
    Board display name.
    """

    token_hash: Mapped[bytes] = mapped_column(
        LargeBinary(32),
        unique=True,
    )
    """
    SHA-256 hash of the board token.
    """

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
    )
    """
    Board's creation date.
    """

    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        onupdate=func.now(),
    )
    """
    Board's last update date.
    """

    last_seen_at: Mapped[datetime | None]
    """
    When the board last requested its pattern, None if it never has.
    """

    pattern_updated_at: Mapped[datetime | None]
    """
    When the current pattern was set, None if there is no pattern. The pattern itself is kept in the file storage.
    """

    user: Mapped[User] = relationship(back_populates="boards")
    """
    User object of the board owner.
    """
