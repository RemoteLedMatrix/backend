from contextlib import AsyncExitStack
from typing import Self
from urllib.parse import SplitResult, urlsplit

from aiomqtt import Client

from src.domain.broker.abstract import AbstractBroker


class MosquittoBroker(AbstractBroker):
    """
    Broker which publishes messages to Mosquitto over MQTT. Used for local development.

    Does not reconnect if the connection is lost.
    """

    def __init__(
            self,
            *,
            client: Client,
            exit_stack: AsyncExitStack,
    ) -> None:
        """
        Initialize the broker.

        :param client: Connected MQTT client.
        :param exit_stack: Exit stack which disconnects the client.
        """

        super().__init__()

        self._client: Client = client
        self._exit_stack: AsyncExitStack = exit_stack

    @classmethod
    async def from_uri(
            cls,
            uri: str,
            *,
            timeout: float | None = None,
    ) -> Self:
        """
        Create a broker instance and connect to Mosquitto.

        :param uri: URI in the format of mqtt://[user:password@]host[:port].
        :param timeout: Timeout of broker operations in seconds, defaults to 5.
        :return: Broker instance.
        :raises ValueError: If the URI is invalid.
        """

        parts: SplitResult = urlsplit(uri)

        hostname: str | None = parts.hostname
        port: int | None = parts.port

        if parts.scheme != "mqtt" or not hostname:
            raise ValueError("Mosquitto broker URI must look like mqtt://[user:password@]host[:port]")

        exit_stack: AsyncExitStack = AsyncExitStack()

        client: Client = await exit_stack.enter_async_context(
            Client(
                hostname,
                port if port is not None else 1883,
                username=parts.username,
                password=parts.password,
                timeout=timeout if timeout is not None else 5,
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
            topic,
            payload,
            qos=qos,
            retain=retain,
        )

    async def dispose(self) -> None:
        await self._exit_stack.aclose()
