from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, LargeBinary, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.models.sql.base import BaseSQLModel

if TYPE_CHECKING:
    from src.domain.models.sql.user import User


class RefreshToken(BaseSQLModel):
    """
    Database refresh token object. Used tokens are kept until they expire for reuse detection.
    """

    __tablename__ = "refresh_tokens"

    __table_args__ = (
        CheckConstraint("octet_length(token_hash) = 32", name="token_hash_length"),
        CheckConstraint("expires_at > created_at", name="expires_after_created"),
        CheckConstraint("used_at IS NULL OR used_at >= created_at", name="used_after_created"),
    )

    token_hash: Mapped[bytes] = mapped_column(
        LargeBinary(32),
        primary_key=True,
    )
    """
    SHA-256 hash of the token.
    """

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    """
    ID of the token owner.
    """

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
    )
    """
    Token's creation date.
    """

    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        onupdate=func.now(),
    )
    """
    Token's last update date.
    """

    expires_at: Mapped[datetime]
    """
    When the token expires.
    """

    used_at: Mapped[datetime | None]
    """
    When the token was exchanged for a new one, None if it was not.
    """

    user: Mapped[User] = relationship(back_populates="refresh_tokens")
    """
    User object of the token owner.
    """
