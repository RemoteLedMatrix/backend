from abc import ABC

from src.domain.ks.abstract import AbstractKS


class KSRepository(ABC):
    """
    Base class for repositories which store data in the key storage.
    """

    def __init__(
            self,
            ks: AbstractKS,
    ) -> None:
        """
        Initialize the repository.

        :param ks: Key storage instance.
        """

        self._ks: AbstractKS = ks

    @property
    def ks(self) -> AbstractKS:
        """
        Key storage used by the repository.

        :return: Key storage instance.
        """

        return self._ks
