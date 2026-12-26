from asyncio import timeout
from json import dumps, loads
from typing import Any, Self

# noinspection PyPackageRequirements
from redis.asyncio import Redis
# noinspection PyPackageRequirements
from redis.exceptions import RedisError

from config import config
from src.domain.enums.time_stamp import TimeStamp
from src.domain.ks.abstract import AbstractKS


class DefaultKS(AbstractKS):
    """
    Key storage backed by Redis or any compatible database, such as ElastiCache.
    """

    def __init__(
            self,
            redis: Redis,
            *,
            namespace: str | None = None,
            ping_timeout: float | None = None,
    ) -> None:
        """
        Initialize the storage.

        :param redis: Redis connection instance.
        :param namespace: Prefix of all keys, defaults to the config value.
        :param ping_timeout: Timeout of the availability check in seconds, defaults to 1.
        """

        super().__init__()

        self._redis: Redis = redis
        self._namespace: str = namespace if namespace is not None else config.ks_namespace
        self._ping_timeout: float = ping_timeout if ping_timeout is not None else 1

    @property
    def connection(self) -> Redis:
        return self._redis

    @classmethod
    def from_uri(
            cls,
            uri: str,
            *,
            namespace: str | None = None,
            socket_timeout: float | None = None,
            connect_timeout: float | None = None,
            ping_timeout: float | None = None,
    ) -> Self:
        """
        Create a storage instance from a URI. Connects on the first operation.

        :param uri: Redis URI, redis:// or rediss:// for TLS.
        :param namespace: Prefix of all keys, defaults to the config value.
        :param socket_timeout: Timeout of a single operation in seconds, defaults to 5.
        :param connect_timeout: Timeout of establishing a connection in seconds, defaults to 5.
        :param ping_timeout: Timeout of the availability check in seconds, defaults to 1.
        :return: Storage instance.
        """

        return cls(
            Redis.from_url(
                uri,
                socket_timeout=socket_timeout if socket_timeout is not None else 5,
                socket_connect_timeout=connect_timeout if connect_timeout is not None else 5,
            ),
            namespace=namespace,
            ping_timeout=ping_timeout,
        )

    def key(
            self,
            *args: str,
            exact: bool = False,
    ) -> str:
        keys: tuple[str, ...] = (*args,) if exact else (self._namespace, *args)
        return ":".join(keys)

    async def set(
            self,
            key: str,
            value: Any,
            *,
            expire: int | None = None,
            exact_key: bool = False,
    ) -> None:
        if expire is None:
            expire = TimeStamp.HOUR

        await self._redis.set(
            self.key(
                key,
                exact=exact_key,
            ),
            dumps(value),
            ex=int(expire),
        )

    async def get(
            self,
            key: str,
            *,
            exact_key: bool = False,
    ) -> Any:
        serialized: bytes | str | None = await self._redis.get(
            self.key(
                key,
                exact=exact_key,
            )
        )

        return loads(serialized) if serialized is not None else None

    async def exists(
            self,
            key: str,
            *,
            exact_key: bool = False,
    ) -> bool:
        return bool(
            await self._redis.exists(
                self.key(
                    key,
                    exact=exact_key,
                )
            )
        )

    async def remove(
            self,
            key: str,
            *,
            exact_key: bool = False,
    ) -> None:
        await self._redis.delete(
            self.key(
                key,
                exact=exact_key,
            )
        )

    async def ping(self) -> bool:
        try:
            async with timeout(self._ping_timeout):
                return bool(await self._redis.ping())
        except (RedisError, OSError, TimeoutError):
            return False

    async def dispose(self) -> None:
        await self._redis.aclose()
