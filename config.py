from typing import ClassVar

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.domain.enums.broker_type import BrokerType
from src.domain.enums.time_stamp import TimeStamp


class Config(BaseSettings):
    """
    Application settings, read from environment variables and the .env file.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
    )

    TITLE: ClassVar[str] = "RemoteLedMatrix"
    """
    Application title.
    """

    api_key: SecretStr = Field(min_length=32)
    """
    API key which authorizes the MQTT broker authorizer.
    """

    jwt_key: SecretStr = Field(min_length=32)
    """
    JWT key for signing access tokens.
    """

    jwt_algorithm: str = "HS256"
    """
    JWT algorithm for signing access tokens.
    """

    access_token_expire: int = Field(default=TimeStamp.MINUTE * 15, gt=0)
    """
    Access token expiration time in seconds.
    """

    refresh_token_expire: int = Field(default=TimeStamp.DAY * 30, gt=0)
    """
    Refresh token expiration time in seconds.
    """

    refresh_token_reuse_grace: int = Field(default=TimeStamp.SECOND * 10, ge=0)
    """
    Time in seconds after a refresh token is used, during which its reuse is treated as a concurrent refresh
    rather than token theft.
    """

    cors_origins: list[str] = []
    """
    Origins of web clients which are allowed to call the API from a browser.
    """

    sql_uri: SecretStr
    """
    URI for database connection.
    """

    aws_region: str = Field(default="eu-north-1", min_length=1)
    """
    AWS region of all services.
    """

    aws_access_key_id: SecretStr | None = None
    """
    AWS access key ID. Not required in AWS, where the instance role is used instead.
    """

    aws_secret_access_key: SecretStr | None = None
    """
    AWS secret access key. Not required in AWS, where the instance role is used instead.
    """

    fs_uri: str | None = None
    """
    URI of an S3-compatible storage. Not required in AWS.
    """

    fs_bucket: str = Field(default="patterns", min_length=3, max_length=63)
    """
    Name of the bucket for pattern files. Must already exist.
    """

    pattern_url_expire: int = Field(default=TimeStamp.MINUTE, gt=0, le=TimeStamp.DAY * 7)
    """
    Expiration time of a pattern download URL in seconds.
    """

    broker_type: BrokerType = BrokerType.IOT
    """
    Type of the MQTT broker.
    """

    broker_uri: SecretStr | None = None
    """
    URI for broker connection. Required only for Mosquitto.
    """

    ks_uri: SecretStr
    """
    URI for key storage connection.
    """

    ks_namespace: str = Field(default="remoteledmatrix", min_length=1)
    """
    Prefix of all keys in the key storage.
    """

    token_bucket_capacity: int = Field(default=30, gt=0)
    """
    Max amount of API usage tokens per user. One token is refilled every second.
    """


config: Config = Config.model_validate({})
