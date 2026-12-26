from ipaddress import ip_address, IPv4Address, IPv6Address, ip_network
from math import ceil
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, HTTPException
from starlette import status
from starlette.requests import Request

from src.api.v1.dependencies.auth import optional_authenticated_user_id
from src.api.v1.dependencies.repositories import token_bucket_repository_dependency
from src.domain.repositories.token_bucket.abstract import AbstractTokenBucketRepository


def _derive_ip_from_request(
        request: Request,
) -> str:
    """
    Derive a token bucket key from the client's IP address.

    IPv6 clients are grouped by a /64 network, as a single client usually owns all of its addresses.

    :param request: API request instance.
    :return: Token bucket key.
    """

    client = request.client
    if client is None:
        return "ip:unknown"

    try:
        ip: IPv4Address | IPv6Address = ip_address(client.host)
    except ValueError:
        return "ip:unknown"

    if ip.version == 6 and isinstance(ip, IPv6Address):
        ipv4: IPv4Address | None = ip.ipv4_mapped

        if ipv4 is not None:
            ip = ipv4
        else:
            return f"ip:{ip_network((ip, 64), strict=False)}"

    return f"ip:{ip}"


async def token_bucket_user_key(
        request: Request,
        user_id: Annotated[UUID | None, Depends(optional_authenticated_user_id)],
) -> str:
    """
    Token bucket key dependency.

    :param request: API request instance.
    :param user_id: Current user's ID, None if not authenticated.
    :return: User ID if authenticated, a key derived from the IP address otherwise.
    """

    if user_id is not None:
        return str(user_id)

    return _derive_ip_from_request(request)


def sufficient_tokens(
        cost: int | float,
) -> Any:
    """
    Create a dependency which limits the rate of requests to an endpoint.

    :param cost: Amount of tokens taken from the client's bucket by each request.
    :return: Dependency which responds with 429 and the Retry-After header if there are not enough tokens.
    """

    async def dependency(
            token_bucket_key: Annotated[str, Depends(token_bucket_user_key)],
            token_bucket_repository: Annotated[AbstractTokenBucketRepository, Depends(token_bucket_repository_dependency)],
    ) -> None:
        retry = await token_bucket_repository.hit(token_bucket_key, cost=cost)

        if retry > 0:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                headers={
                    "Retry-After": str(ceil(retry)),
                },
            )

    return Depends(dependency)
