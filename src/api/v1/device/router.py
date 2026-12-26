from typing import Annotated

from fastapi import APIRouter, Depends, Response
from starlette import status

from config import Config
from src.api.v1.dependencies.auth import authenticated_board, valid_api_key
from src.api.v1.dependencies.infrastructure import config_dependency, fs_dependency
from src.api.v1.dependencies.rate_limiting import sufficient_tokens
from src.api.v1.dependencies.repositories import board_repository_dependency
from src.api.v1.dependencies.services import token_service_dependency
from src.api.v1.device.models import PatternURLModel, VerificationModel, VerifyBoardModel
from src.domain.fs.abstract import AbstractFS
from src.domain.models.sql import Board
from src.domain.repositories.board.abstract import AbstractBoardRepository
from src.domain.security.token_service.abstract import AbstractTokenService

device_router: APIRouter = APIRouter(prefix="/device", tags=["Device"])


@device_router.get(
    "/pattern",
    status_code=status.HTTP_200_OK,
    response_model=PatternURLModel,
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "The board has no pattern"},
    },
    dependencies=(
        sufficient_tokens(1),
    ),
    summary="Get a short-lived download URL of the board's pattern",
)
async def get_pattern(
        board: Annotated[Board, Depends(authenticated_board)],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
        fs: Annotated[AbstractFS, Depends(fs_dependency)],
        config: Annotated[Config, Depends(config_dependency)],
) -> PatternURLModel | Response:
    """
    Get a download URL of the board's current pattern, and mark the board as seen.

    \f
    The URL is returned in the body instead of a redirect: an HTTP client could forward the Authorization
    header to S3, which rejects requests with two authorization methods.
    """

    await board_repository.touch(board.id)

    if board.pattern_updated_at is None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return PatternURLModel(
        url=await fs.presigned_url(
            str(board.id),
            expire=config.pattern_url_expire,
        ),
    )


@device_router.post(
    "/verify",
    status_code=status.HTTP_200_OK,
    response_model=VerificationModel,
    dependencies=(
        Depends(valid_api_key),
    ),
    summary="Verify board credentials (used by the MQTT broker authorizer)",
)
async def verify(
        verify_board_model: VerifyBoardModel,
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
        token_service: Annotated[AbstractTokenService, Depends(token_service_dependency)],
) -> VerificationModel:
    """
    Verify board credentials on behalf of the MQTT broker authorizer.
    """

    board: Board | None = await board_repository.get_by_token(
        verify_board_model.board_id,
        token_service.hash_token(verify_board_model.token),
    )

    return VerificationModel(valid=board is not None)
