from contextlib import AsyncExitStack
from typing import Self

from aiobotocore.client import AioBaseClient
from aiobotocore.session import get_session

from src.domain.broker.abstract import AbstractBroker


class IotBroker(AbstractBroker):
    """
    Broker which publishes messages to AWS IoT Core over HTTPS.
    """

    def __init__(
            self,
            *,
            client: AioBaseClient,
            exit_stack: AsyncExitStack,
    ) -> None:
        """
        Initialize the broker.

        :param client: AWS IoT data client.
        :param exit_stack: Exit stack which closes the client.
        """

        super().__init__()

        self._client: AioBaseClient = client
        self._exit_stack: AsyncExitStack = exit_stack

    @classmethod
    async def from_uri(
            cls,
            uri: str | None,
            *,
            region: str,
            access_key_id: str | None = None,
            secret_access_key: str | None = None,
    ) -> Self:
        """
        Create a broker instance and its client.

        :param uri: IoT data endpoint, resolved by the client if None.
        :param region: AWS region.
        :param access_key_id: AWS access key ID, default credentials are used if None.
        :param secret_access_key: AWS secret access key, default credentials are used if None.
        :return: Broker instance.
        """

        exit_stack: AsyncExitStack = AsyncExitStack()

        client: AioBaseClient = await exit_stack.enter_async_context(
            get_session().create_client(
                "iot-data",
                endpoint_url=uri,
                region_name=region,
                aws_access_key_id=access_key_id,
                aws_secret_access_key=secret_access_key,
            ),
        )

        return cls(
            client=client,
            exit_stack=exit_stack,
        )

    async def publish(
            self,
            topic: str,
            payload: str | bytes,
            *,
            qos: int = 1,
            retain: bool = False,
    ) -> None:
        await self._client.publish(
            topic=topic,
            qos=qos,
            retain=retain,
            payload=payload.encode() if isinstance(payload, str) else payload,
        )

    async def dispose(self) -> None:
        await self._exit_stack.aclose()
