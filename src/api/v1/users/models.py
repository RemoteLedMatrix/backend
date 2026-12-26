from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, EmailStr, StringConstraints

from src.api.v1.models import BaseRequestModel
from src.domain.models.sql import User
from src.domain.models.sql.user import EMAIL_MAX_LENGTH, PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH

Password = Annotated[str, StringConstraints(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)]

RefreshTokenString = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{43}$")]


class RegisterUserModel(BaseRequestModel):
    """
    API model for registering a user.
    """

    email: Annotated[EmailStr, AfterValidator(str.lower)]
    """
    User's email. Converted to lowercase.
    """

    password: Password
    """
    User's password.
    """


class LoginUserModel(BaseRequestModel):
    """
    API model for logging in.
    """

    email: Annotated[str, StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=1,
        max_length=EMAIL_MAX_LENGTH,
    )]
    """
    User's email. Converted to lowercase.
    """

    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)]
    """
    User's password.
    """


class RefreshTokenModel(BaseRequestModel):
    """
    API model for refreshing a token pair and logging out.
    """

    refresh_token: RefreshTokenString
    """
    Refresh token issued with the latest pair.
    """


class UserModel(BaseModel):
    """
    API model of a user.
    """

    user_id: UUID
    """
    User ID.
    """

    email: str
    """
    User's email.
    """

    created_at: datetime
    """
    User's creation date.
    """

    @classmethod
    def from_sql_model(
            cls,
            user: User,
    ) -> UserModel:
        """
        Create an API model from a database object.

        :param user: Database user object.
        :return: API model of the user.
        """

        return cls(
            user_id=user.id,
            email=user.email,
            created_at=user.created_at,
        )
