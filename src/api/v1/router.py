from fastapi import APIRouter

from src.api.v1.boards.router import boards_router
from src.api.v1.device.router import device_router
from src.api.v1.health.router import health_router
from src.api.v1.users.router import users_router

v1_router: APIRouter = APIRouter(prefix="/v1")

v1_router.include_router(health_router)
v1_router.include_router(users_router)
v1_router.include_router(boards_router)
v1_router.include_router(device_router)
