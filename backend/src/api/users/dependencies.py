from typing import Annotated

from fastapi import Depends

from src.api.auth.security import PasswordHasher, get_password_hasher
from src.api.users.repository import AbstractUserRepository, UserRepository
from src.api.users.service import UserService
from src.core.database.connection import SessionDep
from src.core.database.unit_of_work import UnitOfWorkDep


def get_user_repository(session: SessionDep) -> AbstractUserRepository:
    return UserRepository(session)


UserRepositoryDep = Annotated[AbstractUserRepository, Depends(get_user_repository)]


def get_user_service(
    users: UserRepositoryDep,
    uow: UnitOfWorkDep,
    hasher: Annotated[PasswordHasher, Depends(get_password_hasher)],
) -> UserService:
    return UserService(users, uow, hasher)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
