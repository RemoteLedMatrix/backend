from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

from src.domain.models.sql import RefreshToken, User
from src.domain.repositories.user.abstract import AbstractUserRepository


class MemoryUserRepository(AbstractUserRepository):
    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}
        self.refresh_tokens: dict[bytes, RefreshToken] = {}

    async def create(
            self,
            email: str,
            password_hash: str,
    ) -> User | None:
        if await self.get_by_email(email) is not None:
            return None

        user: User = User(
            id=uuid7(),
            email=email,
            password_hash=password_hash,
            created_at=datetime.now(UTC),
        )
        self.users[user.id] = user

        return user

    async def get(
            self,
            user_id: UUID,
    ) -> User | None:
        return self.users.get(user_id)

    async def get_by_email(
            self,
            email: str,
    ) -> User | None:
        return next((user for user in self.users.values() if user.email == email), None)

    async def set_password_hash(
            self,
            user_id: UUID,
            password_hash: str,
    ) -> None:
        self.users[user_id].password_hash = password_hash

    async def add_refresh_token(
            self,
            user_id: UUID,
            token_hash: bytes,
            *,
            expires_in: int,
    ) -> None:
        self.refresh_tokens[token_hash] = RefreshToken(
            token_hash=token_hash,
            user_id=user_id,
            expires_at=datetime.now(UTC) + timedelta(seconds=expires_in),
        )

    async def consume_refresh_token(
            self,
            token_hash: bytes,
    ) -> UUID | None:
        token: RefreshToken | None = self.refresh_tokens.get(token_hash)
        now: datetime = datetime.now(UTC)

        if token is None or token.used_at is not None or token.expires_at <= now:
            return None

        token.used_at = now

        return token.user_id

    async def get_reused_refresh_token(
            self,
            token_hash: bytes,
            *,
            reuse_grace: int,
    ) -> RefreshToken | None:
        token: RefreshToken | None = self.refresh_tokens.get(token_hash)

        if token is None or token.used_at is None:
            return None

        return token if token.used_at < datetime.now(UTC) - timedelta(seconds=reuse_grace) else None

    async def remove_refresh_token(
            self,
            token_hash: bytes,
    ) -> None:
        token: RefreshToken | None = self.refresh_tokens.get(token_hash)

        if token is not None and token.used_at is None:
            del self.refresh_tokens[token_hash]

    async def remove_refresh_tokens(
            self,
            user_id: UUID,
            *,
            expired_only: bool = False,
    ) -> None:
        now: datetime = datetime.now(UTC)

        self.refresh_tokens = {
            token_hash: token
            for token_hash, token in self.refresh_tokens.items()
            if token.user_id != user_id or (expired_only and token.expires_at > now)
        }
