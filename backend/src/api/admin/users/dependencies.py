from typing import Annotated

from fastapi import Depends

from src.api.admin.users.service import AdminUserService
from src.api.users.dependencies import UserRepositoryDep
from src.core.database.unit_of_work import UnitOfWorkDep


def get_admin_user_service(users: UserRepositoryDep, uow: UnitOfWorkDep) -> AdminUserService:
    return AdminUserService(users, uow)


AdminUserServiceDep = Annotated[AdminUserService, Depends(get_admin_user_service)]
