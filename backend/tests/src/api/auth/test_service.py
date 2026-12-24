import pytest

from src.api.auth.exceptions import InactiveUserError, InvalidCredentialsError
from src.api.auth.schemas import LoginRequest, RegisterRequest
from src.api.auth.security import PasswordHasher, TokenManager
from src.api.auth.service import AuthService
from src.api.users.exceptions import UserAlreadyExistsError
from tests.fakes import FakeUnitOfWork, InMemoryUserRepository


@pytest.fixture
def service(
    user_repository: InMemoryUserRepository, uow: FakeUnitOfWork, hasher: PasswordHasher, token_manager: TokenManager
) -> AuthService:
    return AuthService(user_repository, uow, hasher, token_manager)


async def test_register_creates_user_and_commits(service: AuthService, uow: FakeUnitOfWork) -> None:
    user = await service.register(RegisterRequest(email="New@Example.com", password="password123"))
    assert user.email == "new@example.com"  # email нормализуется
    assert uow.commits == 1


async def test_register_duplicate_email(service: AuthService) -> None:
    await service.register(RegisterRequest(email="a@example.com", password="password123"))
    with pytest.raises(UserAlreadyExistsError):
        await service.register(RegisterRequest(email="A@example.com", password="password123"))


async def test_login_and_authenticate(service: AuthService) -> None:
    await service.register(RegisterRequest(email="a@example.com", password="password123"))
    tokens = await service.login(LoginRequest(email="a@example.com", password="password123"))

    current = await service.authenticate(tokens.access_token)
    assert current.email == "a@example.com"

    refreshed = await service.refresh(tokens.refresh_token)
    assert refreshed.access_token


async def test_login_wrong_password(service: AuthService) -> None:
    await service.register(RegisterRequest(email="a@example.com", password="password123"))
    with pytest.raises(InvalidCredentialsError):
        await service.login(LoginRequest(email="a@example.com", password="wrong-password"))


async def test_login_inactive_user(service: AuthService, user_repository: InMemoryUserRepository) -> None:
    created = await service.register(RegisterRequest(email="a@example.com", password="password123"))
    user_repository.users[created.id].is_active = False
    with pytest.raises(InactiveUserError):
        await service.login(LoginRequest(email="a@example.com", password="password123"))
