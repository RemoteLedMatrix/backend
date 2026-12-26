from json import loads

from src.domain.broker.abstract import AbstractBroker


class MemoryBroker(AbstractBroker):
    def __init__(self) -> None:
        self.events: list[tuple[str, str]] = []

    async def publish(
            self,
            topic: str,
            payload: str | bytes,
            *,
            qos: int = 1,
            retain: bool = False,
    ) -> None:
        self.events.append((topic, loads(payload)["event"]))

    async def dispose(self) -> None:
        ...
