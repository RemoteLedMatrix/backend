from abc import ABC, abstractmethod


class AbstractTokenBucketRepository(ABC):
    """
    Base class for token bucket repositories, which are used for rate limiting.

    Each client has a bucket of tokens which is constantly refilled, and each request takes tokens out of it.
    """

    @abstractmethod
    async def hit(
            self,
            user_key: str,
            cost: int | float,
    ) -> int | float:
        """
        Take tokens from a client's bucket. Takes nothing if there are not enough of them.

        :param user_key: Unique key of the client.
        :param cost: Amount of tokens to take.
        :return: Time in seconds until there are enough tokens, 0 if they have been taken.
        """
