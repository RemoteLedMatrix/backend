from abc import ABC

from sqlalchemy.ext.asyncio import AsyncSession


class SQLRepository(ABC):
    """
    Base class for repositories which store data in the SQL database. Does not commit the session.
    """

    def __init__(
            self,
            session: AsyncSession,
    ) -> None:
        """
        Initialize the repository.

        :param session: Database session instance.
        """

        self._session: AsyncSession = session

    @property
    def session(self) -> AsyncSession:
        """
        Database session used by the repository.

        :return: Database session instance.
        """

        return self._session
