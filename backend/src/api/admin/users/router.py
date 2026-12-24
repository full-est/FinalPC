from typing import Annotated

from fastapi import APIRouter, Query

from src.api.admin.users.dependencies import AdminUserServiceDep
from src.api.admin.users.schemas import AdminUserRead, AdminUserUpdate
from src.api.auth.dependencies import CurrentAdmin
from src.api.users.schemas import UserFilters
from src.schemas.base import Page

router = APIRouter(prefix="/users", tags=["Admin: Users"])


@router.get("", response_model=Page[AdminUserRead])
async def list_users(filters: Annotated[UserFilters, Query()], service: AdminUserServiceDep) -> Page[AdminUserRead]:
    return await service.list_users(filters)


@router.get("/{user_id}", response_model=AdminUserRead)
async def get_user(user_id: int, service: AdminUserServiceDep) -> AdminUserRead:
    return await service.get_user(user_id)


@router.patch("/{user_id}", response_model=AdminUserRead)
async def update_user(
    user_id: int, data: AdminUserUpdate, admin: CurrentAdmin, service: AdminUserServiceDep
) -> AdminUserRead:
    """Сменить роль или заблокировать пользователя."""
    return await service.update_user(admin.id, user_id, data)
