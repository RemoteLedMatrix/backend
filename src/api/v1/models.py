from typing import Literal

from pydantic import BaseModel, ConfigDict, PositiveInt


class BaseRequestModel(BaseModel):
    """
    Base class for all request bodies. Rejects unknown fields.
    """

    model_config = ConfigDict(
        extra="forbid",
    )


class AuthTokensModel(BaseModel):
    """
    API model of a token pair issued to a user.
    """

    access_token: str
    """
    JWT for authorizing requests.
    """

    refresh_token: str
    """
    Single-use token for getting a new pair.
    """

    token_type: Literal["bearer"] = "bearer"
    """
    Authorization scheme of the access token.
    """

    expires_in: PositiveInt
    """
    Access token expiration time in seconds.
    """
