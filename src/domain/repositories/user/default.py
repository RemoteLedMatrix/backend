from datetime import timedelta
from uuid import UUID, uuid7

from sqlalchemy import select, update, delete, func
from sqlalchemy.dialects.postgresql import insert

from src.domain.models.sql import RefreshToken, User
from src.domain.repositories.sql import SQLRepository
from src.domain.repositories.user.abstract import AbstractUserRepository


class DefaultUserRepository(SQLRepository, AbstractUserRepository):
    """
    User repository backed by the SQL database.
    """

    async def create(
            self,
            email: str,
            password_hash: str,
    ) -> User | None:
        return await self.session.scalar(
            insert(User)
            .values(
                id=uuid7(),
                email=email,
                password_hash=password_hash,
            )
            .on_conflict_do_nothing(index_elements=[User.email])
            .returning(User)
        )

    async def get(
            self,
            user_id: UUID,
    ) -> User | None:
        return await self.session.scalar(
            select(User)
            .where(User.id == user_id)
        )

    async def get_by_email(
            self,
            email: str,
    ) -> User | None:
        return await self.session.scalar(
            select(User)
            .where(User.email == email)
        )

    async def set_password_hash(
            self,
            user_id: UUID,
            password_hash: str,
    ) -> None:
        await self.session.execute(
            update(User)
            .where(User.id == user_id)
            .values(password_hash=password_hash)
        )

    async def add_refresh_token(
            self,
            user_id: UUID,
            token_hash: bytes,
            *,
            expires_in: int,
    ) -> None:
        self.session.add(
            RefreshToken(
                token_hash=token_hash,
                user_id=user_id,
                expires_at=func.now() + timedelta(seconds=expires_in),
            )
        )
        await self.session.flush()

    async def consume_refresh_token(
            self,
            token_hash: bytes,
    ) -> UUID | None:
        return await self.session.scalar(
            update(RefreshToken)
            .where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.used_at.is_(None),
                RefreshToken.expires_at > func.now(),
            )
            .values(used_at=func.now())
            .returning(RefreshToken.user_id)
        )

    async def get_reused_refresh_token(
            self,
            token_hash: bytes,
            *,
            reuse_grace: int,
    ) -> RefreshToken | None:
        return await self.session.scalar(
            select(RefreshToken)
            .where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.used_at < func.now() - timedelta(seconds=reuse_grace),
            )
        )

    async def remove_refresh_token(
            self,
            token_hash: bytes,
    ) -> None:
        await self.session.execute(
            delete(RefreshToken)
            .where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.used_at.is_(None),
            )
        )

    async def remove_refresh_tokens(
            self,
            user_id: UUID,
            *,
            expired_only: bool = False,
    ) -> None:
        statement = (
            delete(RefreshToken)
            .where(RefreshToken.user_id == user_id)
        )

        if expired_only:
            statement = statement.where(RefreshToken.expires_at <= func.now())

        await self.session.execute(statement)
