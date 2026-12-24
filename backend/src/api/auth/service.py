from src.api.auth.exceptions import InactiveUserError, InvalidCredentialsError, InvalidTokenError
from src.api.auth.schemas import AuthenticatedUser, LoginRequest, RegisterRequest, TokenPair
from src.api.auth.security import PasswordHasher, TokenManager, TokenType
from src.api.users.exceptions import UserAlreadyExistsError
from src.api.users.repository import AbstractUserRepository
from src.api.users.schemas import UserRead
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import User


class AuthService:
    def __init__(
        self,
        users: AbstractUserRepository,
        uow: AbstractUnitOfWork,
        hasher: PasswordHasher,
        tokens: TokenManager,
    ) -> None:
        self._users = users
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens

    async def register(self, data: RegisterRequest) -> UserRead:
        if await self._users.get_by_email(data.email) is not None:
            raise UserAlreadyExistsError

        user = User(
            email=data.email,
            hashed_password=self._hasher.hash(data.password),
            full_name=data.full_name,
            phone=data.phone,
        )
        await self._users.add(user)
        await self._uow.commit()
        return UserRead.model_validate(user)

    async def login(self, data: LoginRequest) -> TokenPair:
        user = await self._users.get_by_email(data.email)
        if user is None or not self._hasher.verify(data.password, user.hashed_password):
            raise InvalidCredentialsError
        self._ensure_active(user)
        return self._issue_tokens(user.id)

    async def refresh(self, refresh_token: str) -> TokenPair:
        payload = self._tokens.decode(refresh_token, TokenType.REFRESH)
        user = await self._users.get(payload.user_id)
        if user is None:
            raise InvalidTokenError
        self._ensure_active(user)
        return self._issue_tokens(user.id)

    async def authenticate(self, access_token: str) -> AuthenticatedUser:
        payload = self._tokens.decode(access_token, TokenType.ACCESS)
        user = await self._users.get(payload.user_id)
        if user is None:
            raise InvalidTokenError
        self._ensure_active(user)
        return AuthenticatedUser.model_validate(user)

    def _issue_tokens(self, user_id: int) -> TokenPair:
        return TokenPair(
            access_token=self._tokens.create_token(user_id, TokenType.ACCESS),
            refresh_token=self._tokens.create_token(user_id, TokenType.REFRESH),
        )

    @staticmethod
    def _ensure_active(user: User) -> None:
        if not user.is_active:
            raise InactiveUserError
