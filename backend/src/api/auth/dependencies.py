from datetime import timedelta
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.api.auth.exceptions import AdminRequiredError
from src.api.auth.schemas import AuthenticatedUser
from src.api.auth.security import PasswordHasher, TokenManager, get_password_hasher
from src.api.auth.service import AuthService
from src.api.users.dependencies import UserRepositoryDep
from src.config import get_settings
from src.core.database.unit_of_work import UnitOfWorkDep
from src.exceptions import AuthenticationError


@lru_cache
def get_token_manager() -> TokenManager:
    settings = get_settings()
    return TokenManager(
        secret_key=settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
        access_ttl=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        refresh_ttl=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def get_auth_service(
    users: UserRepositoryDep,
    uow: UnitOfWorkDep,
    hasher: Annotated[PasswordHasher, Depends(get_password_hasher)],
    tokens: Annotated[TokenManager, Depends(get_token_manager)],
) -> AuthService:
    return AuthService(users, uow, hasher, tokens)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    service: AuthServiceDep,
) -> AuthenticatedUser:
    if credentials is None:
        raise AuthenticationError
    return await service.authenticate(credentials.credentials)


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]


async def get_current_admin(user: CurrentUser) -> AuthenticatedUser:
    if not user.is_admin:
        raise AdminRequiredError
    return user


CurrentAdmin = Annotated[AuthenticatedUser, Depends(get_current_admin)]
