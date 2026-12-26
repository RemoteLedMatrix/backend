from enum import StrEnum


class BrokerType(StrEnum):
    """
    Enum of supported MQTT brokers.
    """

    IOT = "iot"
    """
    AWS IoT Core.
    """

    MOSQUITTO = "mosquitto"
    """
    Mosquitto, for local development.
    """
