from abc import ABC, abstractmethod


class AbstractBroker(ABC):
    """
    Base class for MQTT brokers. Only publishes messages, clients receive them directly from the broker.
    """

    @abstractmethod
    async def publish(
            self,
            topic: str,
            payload: str | bytes,
            *,
            qos: int = 1,
            retain: bool = False,
    ) -> None:
        """
        Publish a message to a topic.

        :param topic: Topic to publish to.
        :param payload: Message content.
        :param qos: Delivery guarantee: 0 for at most once, 1 for at least once.
        :param retain: Whether the broker should keep the message for clients which subscribe later.
        """

    @abstractmethod
    async def dispose(self) -> None:
        """
        Close the broker connection.
        """
