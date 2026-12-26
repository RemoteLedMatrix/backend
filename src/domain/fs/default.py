from asyncio import timeout
from contextlib import AsyncExitStack
from typing import Self

from aiobotocore.client import AioBaseClient
from aiobotocore.session import get_session
from botocore.exceptions import BotoCoreError, ClientError

from src.domain.fs.abstract import AbstractFS


class DefaultFS(AbstractFS):
    """
    File storage backed by a bucket in S3 or any S3-compatible storage.
    """

    def __init__(
            self,
            *,
            client: AioBaseClient,
            exit_stack: AsyncExitStack,
            bucket: str,
            ping_timeout: float | None = None,
    ) -> None:
        """
        Initialize the storage.

        :param client: S3 client.
        :param exit_stack: Exit stack which closes the client.
        :param bucket: Bucket name.
        :param ping_timeout: Timeout of the availability check in seconds, defaults to 1.
        """

        super().__init__()

        self._client: AioBaseClient = client
        self._exit_stack: AsyncExitStack = exit_stack
        self._bucket: str = bucket
        self._ping_timeout: float = ping_timeout if ping_timeout is not None else 1

    @classmethod
    async def from_uri(
            cls,
            uri: str | None,
            *,
            bucket: str,
            region: str,
            access_key_id: str | None = None,
            secret_access_key: str | None = None,
            ping_timeout: float | None = None,
    ) -> Self:
        """
        Create a storage instance and its client.

        :param uri: URI of an S3-compatible storage, AWS S3 is used if None.
        :param bucket: Bucket name.
        :param region: AWS region.
        :param access_key_id: AWS access key ID, default credentials are used if None.
        :param secret_access_key: AWS secret access key, default credentials are used if None.
        :param ping_timeout: Timeout of the availability check in seconds, defaults to 1.
        :return: Storage instance.
        """

        exit_stack: AsyncExitStack = AsyncExitStack()

        client: AioBaseClient = await exit_stack.enter_async_context(
            get_session().create_client(
                "s3",
                endpoint_url=uri,
                region_name=region,
                aws_access_key_id=access_key_id,
                aws_secret_access_key=secret_access_key,
            ),
        )

        return cls(
            client=client,
            exit_stack=exit_stack,
            bucket=bucket,
            ping_timeout=ping_timeout,
        )

    async def put(self, key: str, content: str | bytes) -> None:
        await self._client.put_object(
            Bucket=self._bucket,
            Key=key,
            Body=content.encode() if isinstance(content, str) else content,
        )

    async def get(self, key: str) -> bytes | None:
        try:
            response = await self._client.get_object(Bucket=self._bucket, Key=key)
        except ClientError as exception:
            if exception.response["Error"]["Code"] == "NoSuchKey":
                return None
            raise

        async with response["Body"] as body:
            return await body.read()

    async def exists(self, key: str) -> bool:
        try:
            await self._client.head_object(Bucket=self._bucket, Key=key)
        except ClientError as exception:
            if exception.response["Error"]["Code"] in ("404", "NoSuchKey"):
                return False
            raise

        return True

    async def delete(self, key: str) -> None:
        await self._client.delete_object(Bucket=self._bucket, Key=key)

    async def presigned_url(self, key: str, *, expire: int) -> str:
        return await self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": key},
            ExpiresIn=expire,
        )

    async def ping(self) -> bool:
        try:
            async with timeout(self._ping_timeout):
                await self._client.head_bucket(Bucket=self._bucket)
        except (BotoCoreError, ClientError, OSError, TimeoutError):
            return False

        return True

    async def dispose(self) -> None:
        await self._exit_stack.aclose()
