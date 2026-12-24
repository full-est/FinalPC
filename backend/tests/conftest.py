from collections.abc import AsyncIterator
from datetime import timedelta

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from src.api.auth.dependencies import get_token_manager
from src.api.auth.security import PasswordHasher, TokenManager
from src.api.users.dependencies import get_user_repository
from src.core.database.unit_of_work import get_unit_of_work
from src.main import create_app
from tests.fakes import FakeUnitOfWork, InMemoryUserRepository


@pytest.fixture
def uow() -> FakeUnitOfWork:
    return FakeUnitOfWork()


@pytest.fixture
def user_repository() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def hasher() -> PasswordHasher:
    return PasswordHasher()


@pytest.fixture
def token_manager() -> TokenManager:
    return TokenManager(
        secret_key="test-secret-key-with-enough-length-32b",
        algorithm="HS256",
        access_ttl=timedelta(minutes=5),
        refresh_ttl=timedelta(days=1),
    )


@pytest.fixture
def app(uow: FakeUnitOfWork, user_repository: InMemoryUserRepository, token_manager: TokenManager) -> FastAPI:
    """Приложение, в котором слой данных подменён на in-memory фейки."""
    application = create_app()
    application.dependency_overrides[get_unit_of_work] = lambda: uow
    application.dependency_overrides[get_user_repository] = lambda: user_repository
    application.dependency_overrides[get_token_manager] = lambda: token_manager
    return application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/v1") as ac:
        yield ac
