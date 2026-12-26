from abc import ABC, abstractmethod
from typing import Final

PATTERN_MAX_SIZE: Final[int] = 4096


class AbstractPatternValidator(ABC):
    """
    Base class for pattern validators.
    """

    @abstractmethod
    async def validate(
            self,
            code: str,
    ) -> None:
        """
        Check that a pattern is safe to be sent to a board.

        :param code: Lua source code of the pattern.
        :raises InvalidPatternError: If the pattern is invalid.
        """
