from fastapi import APIRouter, status

from src.api.auth.dependencies import CurrentUser
from src.api.users.dependencies import UserServiceDep
from src.api.users.schemas import PasswordChange, UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
async def get_me(user: CurrentUser, service: UserServiceDep) -> UserRead:
    return await service.get_profile(user.id)


@router.patch("/me", response_model=UserRead)
async def update_me(data: UserUpdate, user: CurrentUser, service: UserServiceDep) -> UserRead:
    return await service.update_profile(user.id, data)


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(data: PasswordChange, user: CurrentUser, service: UserServiceDep) -> None:
    await service.change_password(user.id, data)
