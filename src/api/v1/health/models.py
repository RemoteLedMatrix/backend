from enum import StrEnum

from pydantic import BaseModel


class HealthStatus(StrEnum):
    """
    Enum of service health statuses.
    """

    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"


class HealthModel(BaseModel):
    """
    API model of service health.
    """

    status: HealthStatus
    """
    Overall health status.
    """
