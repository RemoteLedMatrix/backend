from src.domain.repositories.token_bucket.abstract import AbstractTokenBucketRepository


class MemoryTokenBucketRepository(AbstractTokenBucketRepository):
    def __init__(self) -> None:
        self.capacity: int | float = float("inf")
        self.spent: dict[str, int | float] = {}

    async def hit(
            self,
            user_key: str,
            cost: int | float,
    ) -> int | float:
        spent: int | float = self.spent.get(user_key, 0) + cost

        if spent > self.capacity:
            return spent - self.capacity

        self.spent[user_key] = spent

        return 0
