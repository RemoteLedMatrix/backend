from typing import Awaitable, Callable, ClassVar

from config import Config
from src.domain.broker.abstract import AbstractBroker
from src.domain.broker.iot import IotBroker
from src.domain.broker.mosquitto import MosquittoBroker
from src.domain.enums.broker_type import BrokerType


async def _create_iot_broker(config: Config) -> AbstractBroker:
    """
    Create an IoT Core broker using config values.

    :param config: Config instance.
    :return: Broker instance.
    """

    return await IotBroker.from_uri(
        config.broker_uri.get_secret_value() if config.broker_uri is not None else None,
        region=config.aws_region,
        access_key_id=config.aws_access_key_id.get_secret_value() if config.aws_access_key_id is not None else None,
        secret_access_key=config.aws_secret_access_key.get_secret_value() if config.aws_secret_access_key is not None else None,
    )


async def _create_mosquitto_broker(config: Config) -> AbstractBroker:
    """
    Create a Mosquitto broker using config values.

    :param config: Config instance.
    :return: Broker instance.
    :raises ValueError: If broker URI is not set.
    """

    if config.broker_uri is None:
        raise ValueError("Broker URI is required for Mosquitto broker")

    return await MosquittoBroker.from_uri(
        config.broker_uri.get_secret_value(),
    )


class BrokerFactory:
    """
    Factory which creates a broker selected in the config.
    """

    _CREATORS: ClassVar[dict[BrokerType, Callable[[Config], Awaitable[AbstractBroker]]]] = {
        BrokerType.IOT: _create_iot_broker,
        BrokerType.MOSQUITTO: _create_mosquitto_broker,
    }

    @classmethod
    async def create_broker(
            cls,
            broker_type: BrokerType,
            config: Config,
    ) -> AbstractBroker:
        """
        Create a broker of a given type.

        :param broker_type: Type of the broker.
        :param config: Config instance.
        :return: Broker instance.
        """

        return await cls._CREATORS[broker_type](config)
