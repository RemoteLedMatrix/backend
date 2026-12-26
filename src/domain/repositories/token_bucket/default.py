# noinspection PyPackageRequirements
from redis.commands.core import AsyncScript

from config import config
from src.domain.ks.abstract import AbstractKS
from src.domain.repositories.ks import KSRepository
from src.domain.repositories.token_bucket.abstract import AbstractTokenBucketRepository
from src.domain.scripts.token_bucket import TOKEN_BUCKET_SCRIPT


class DefaultTokenBucketRepository(KSRepository, AbstractTokenBucketRepository):
    """
    Token bucket repository backed by the key storage.

    Buckets are updated by an atomic Lua script, so the limit is shared by all application instances.
    """

    def __init__(
            self,
            ks: AbstractKS,
            *,
            capacity: int | float | None = None,
    ) -> None:
        """
        Initialize the repository.

        :param ks: Key storage instance.
        :param capacity: Max amount of tokens in a bucket, defaults to the config value.
        """

        super().__init__(ks)

        self._script: AsyncScript = ks.connection.register_script(TOKEN_BUCKET_SCRIPT)
        self._capacity: int | float = capacity if capacity is not None else config.token_bucket_capacity

    async def hit(
            self,
            user_key: str,
            cost: int | float,
    ) -> int | float:
        return float(
            await self._script(
                keys=[self._ks.key("token_bucket", user_key)],
                args=[self._capacity, cost],
            )
        )
