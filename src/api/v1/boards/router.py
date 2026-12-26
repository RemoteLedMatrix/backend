from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends
from starlette import status

from src.api.logger import logger
from src.api.v1.boards.models import (
    BoardCollectionModel,
    BoardCredentialsModel,
    BoardModel,
    CreateBoardModel,
    PatternModel,
)
from src.api.v1.dependencies.auth import authenticated_user_id
from src.api.v1.dependencies.infrastructure import broker_dependency, fs_dependency
from src.api.v1.dependencies.rate_limiting import sufficient_tokens
from src.api.v1.dependencies.repositories import board_repository_dependency
from src.api.v1.dependencies.services import pattern_validator_dependency, token_service_dependency
from src.api.v1.exceptions.invalid_value import InvalidValueError
from src.api.v1.exceptions.not_found import NotFoundError
from src.domain.broker.abstract import AbstractBroker
from src.domain.enums.board_event_type import BoardEventType
from src.domain.exceptions.invalid_pattern import InvalidPatternError
from src.domain.fs.abstract import AbstractFS
from src.domain.models.broker.board_event import BoardEvent
from src.domain.models.sql import Board
from src.domain.repositories.board.abstract import AbstractBoardRepository
from src.domain.security.token_service.abstract import AbstractTokenService
from src.domain.validators.pattern.abstract import AbstractPatternValidator

boards_router: APIRouter = APIRouter(prefix="/boards", tags=["Boards"])


async def _publish(
        broker: AbstractBroker,
        board_id: UUID,
        event_type: BoardEventType,
) -> None:
    """
    Notify a board about an event.

    Runs as a background task after the response is sent, so a failure is only logged. The event is retained:
    a board which is offline receives it after reconnecting.

    :param broker: Broker instance.
    :param board_id: Board ID.
    :param event_type: Type of the event.
    """

    try:
        await broker.publish(
            f"boards/{board_id}/events",
            BoardEvent(event=event_type).model_dump_json(),
            retain=True,
        )
    except Exception as exception:
        logger.exception("Failed to publish %s to board %s: %r", event_type, board_id, exception)


@boards_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=BoardCredentialsModel,
    dependencies=(
        sufficient_tokens(10),
    ),
    summary="Create a board and get its token (returned only once)",
)
async def create(
        create_board_model: CreateBoardModel,
        user_id: Annotated[UUID, Depends(authenticated_user_id)],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
        token_service: Annotated[AbstractTokenService, Depends(token_service_dependency)],
) -> BoardCredentialsModel:
    """
    Create a board owned by the current user.

    Only a hash of the token is stored, so the token cannot be retrieved later.
    """

    token: str = token_service.create_token()

    board: Board = await board_repository.create(
        user_id,
        token_service.hash_token(token),
        name=create_board_model.name or None,
    )

    logger.info("Created board %s of user %s", board.id, user_id)

    return BoardCredentialsModel(
        board=BoardModel.from_sql_model(board),
        token=token,
    )


@boards_router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=BoardCollectionModel,
    dependencies=(
        sufficient_tokens(2.5),
    ),
    summary="Get all boards of the current user",
)
async def get_all(
        user_id: Annotated[UUID, Depends(authenticated_user_id)],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
) -> BoardCollectionModel:
    """
    Get all boards owned by the current user.
    """

    return BoardCollectionModel(
        boards=tuple[BoardModel, ...](
            BoardModel.from_sql_model(board)
            for board in await board_repository.get_all(user_id)
        )
    )


@boards_router.get(
    "/{board_id}",
    status_code=status.HTTP_200_OK,
    response_model=BoardModel,
    dependencies=(
        sufficient_tokens(1),
    ),
    summary="Get a board of the current user",
)
async def get(
        board_id: UUID,
        user_id: Annotated[UUID, Depends(authenticated_user_id)],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
) -> BoardModel:
    """
    Get a single board owned by the current user.

    \f
    :raises NotFoundError: If the board does not exist or belongs to another user.
    """

    board: Board | None = await board_repository.get(user_id, board_id)

    if board is None:
        raise NotFoundError("Board not found")

    return BoardModel.from_sql_model(board)


@boards_router.delete(
    "/{board_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=(
        sufficient_tokens(5),
    ),
    summary="Delete a board of the current user",
)
async def delete(
        board_id: UUID,
        background_tasks: BackgroundTasks,
        user_id: Annotated[UUID, Depends(authenticated_user_id)],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
        fs: Annotated[AbstractFS, Depends(fs_dependency)],
        broker: Annotated[AbstractBroker, Depends(broker_dependency)],
) -> None:
    """
    Delete a board together with its pattern, and notify the board.

    \f
    :raises NotFoundError: If the board does not exist or belongs to another user.
    """

    if not await board_repository.delete(user_id, board_id):
        raise NotFoundError("Board not found")

    await fs.delete(str(board_id))

    background_tasks.add_task(_publish, broker, board_id, BoardEventType.BOARD_DELETED)

    logger.info("Deleted board %s of user %s", board_id, user_id)


@boards_router.put(
    "/{board_id}/pattern",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=(
        sufficient_tokens(5),
    ),
    summary="Validate a pattern and send it to the board",
)
async def set_pattern(
        board_id: UUID,
        pattern_model: PatternModel,
        background_tasks: BackgroundTasks,
        user_id: Annotated[UUID, Depends(authenticated_user_id)],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
        fs: Annotated[AbstractFS, Depends(fs_dependency)],
        broker: Annotated[AbstractBroker, Depends(broker_dependency)],
        pattern_validator: Annotated[AbstractPatternValidator, Depends(pattern_validator_dependency)],
) -> None:
    """
    Validate a pattern, save it and notify the board.

    \f
    The board is locked until the end of the request. Otherwise, a concurrent delete could remove the board
    between the storage write and the commit, leaving an orphaned pattern file.

    :raises NotFoundError: If the board does not exist or belongs to another user.
    :raises InvalidValueError: If the pattern does not pass validation.
    """

    board: Board | None = await board_repository.get(user_id, board_id, lock=True)

    if board is None:
        raise NotFoundError("Board not found")

    try:
        await pattern_validator.validate(pattern_model.code)
    except InvalidPatternError as exception:
        raise InvalidValueError(str(exception))

    await fs.put(str(board_id), pattern_model.code)
    await board_repository.mark_pattern_updated(board_id)

    background_tasks.add_task(_publish, broker, board_id, BoardEventType.PATTERN_CHANGED)

    logger.info("Updated pattern of board %s", board_id)


@boards_router.get(
    "/{board_id}/pattern",
    status_code=status.HTTP_200_OK,
    response_model=PatternModel,
    dependencies=(
        sufficient_tokens(2.5),
    ),
    summary="Get the pattern of a board",
)
async def get_pattern(
        board_id: UUID,
        user_id: Annotated[UUID, Depends(authenticated_user_id)],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
        fs: Annotated[AbstractFS, Depends(fs_dependency)],
) -> PatternModel:
    """
    Get source code of the board's current pattern.

    \f
    :raises NotFoundError: If the board does not exist, belongs to another user or has no pattern.
    """

    board: Board | None = await board_repository.get(user_id, board_id)

    if board is None:
        raise NotFoundError("Board not found")

    content: bytes | None = await fs.get(str(board_id)) if board.pattern_updated_at is not None else None

    if content is None:
        raise NotFoundError("Pattern not found")

    return PatternModel(code=content.decode())


@boards_router.delete(
    "/{board_id}/pattern",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=(
        sufficient_tokens(5),
    ),
    summary="Delete the pattern of a board",
)
async def delete_pattern(
        board_id: UUID,
        background_tasks: BackgroundTasks,
        user_id: Annotated[UUID, Depends(authenticated_user_id)],
        board_repository: Annotated[AbstractBoardRepository, Depends(board_repository_dependency)],
        fs: Annotated[AbstractFS, Depends(fs_dependency)],
        broker: Annotated[AbstractBroker, Depends(broker_dependency)],
) -> None:
    """
    Delete the board's current pattern and notify the board. Does nothing if there is no pattern.

    \f
    The file is deleted within the request while the board is locked. Otherwise, a late deletion could remove
    a pattern which was set right after this request.

    :raises NotFoundError: If the board does not exist or belongs to another user.
    """

    board: Board | None = await board_repository.get(user_id, board_id, lock=True)

    if board is None:
        raise NotFoundError("Board not found")

    if board.pattern_updated_at is None:
        return

    await fs.delete(str(board_id))
    await board_repository.mark_pattern_deleted(board_id)

    background_tasks.add_task(_publish, broker, board_id, BoardEventType.PATTERN_CHANGED)

    logger.info("Deleted pattern of board %s", board_id)
