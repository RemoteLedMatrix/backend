class Pingable:
    def __init__(self) -> None:
        self.healthy: bool = True

    async def ping(self) -> bool:
        return self.healthy
