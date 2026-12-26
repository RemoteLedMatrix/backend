import logging

from starlette import status

logger: logging.Logger = logging.getLogger("remoteledmatrix")


class HealthCheckFilter(logging.Filter):
    """
    Access log filter which hides successful health checks, as the load balancer sends them constantly.
    Enabled in logging.json.
    """

    def filter(
            self,
            record: logging.LogRecord,
    ) -> bool:
        match record.args:
            case (_, _, str(path), _, status.HTTP_200_OK):
                return path != "/api/v1/health"

        return True
