from pydantic import BaseModel, ConfigDict


class BaseBrokerModel(BaseModel):
    """
    Base class for all messages sent through the broker.
    """

    model_config = ConfigDict(
        frozen=True,
    )
