from datetime import datetime
from typing import TYPE_CHECKING, Final
from uuid import UUID

from sqlalchemy import CheckConstraint, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.models.sql.base import BaseSQLModel

if TYPE_CHECKING:
    from src.domain.models.sql.board import Board
    from src.domain.models.sql.refresh_token import RefreshToken

EMAIL_MAX_LENGTH: Final[int] = 320

PASSWORD_MIN_LENGTH: Final[int] = 8

PASSWORD_MAX_LENGTH: Final[int] = 128


class User(BaseSQLModel):
    """
    Database user object.
    """

    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint("email <> ''", name="email_not_empty"),
        CheckConstraint("email = lower(btrim(email))", name="email_normalized"),
        CheckConstraint("password_hash <> ''", name="password_hash_not_empty"),
    )

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
    )
    """
    UUID.
    """

    email: Mapped[str] = mapped_column(
        String(EMAIL_MAX_LENGTH),
        unique=True,
    )
    """
    User's email in lowercase.
    """

    password_hash: Mapped[str] = mapped_column(
        String(256),
    )
    """
    Argon2 hash of the user's password.
    """

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
    )
    """
    User's creation date.
    """

    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        onupdate=func.now(),
    )
    """
    User's last update date.
    """

    boards: Mapped[list[Board]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    """
    All boards owned by the user.
    """

    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    """
    All refresh tokens issued to the user.
    """
