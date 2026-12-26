from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum as SQLEnum, MetaData
from sqlalchemy.orm import DeclarativeBase


class BaseSQLModel(DeclarativeBase):
    """
    Declarative base shared by all SQLAlchemy ORM models.
    """

    if TYPE_CHECKING:
        def __init__(self, **kwargs: Any) -> None:
            """
            Initialize the object. The actual constructor is added by SQLAlchemy at runtime.

            :param kwargs: Values of mapped attributes.
            """

            super().__init__(**kwargs)

    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )

    type_annotation_map = {
        datetime: DateTime(timezone=True),
        Enum: SQLEnum(Enum, values_callable=lambda e: [m.value for m in e]),
    }
