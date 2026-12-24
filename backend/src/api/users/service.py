from src.api.auth.security import PasswordHasher
from src.api.users.exceptions import UserNotFoundError, WrongPasswordError
from src.api.users.repository import AbstractUserRepository
from src.api.users.schemas import PasswordChange, UserRead, UserUpdate
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import User


class UserService:
    """Личный кабинет: профиль и смена пароля."""

    def __init__(self, users: AbstractUserRepository, uow: AbstractUnitOfWork, hasher: PasswordHasher) -> None:
        self._users = users
        self._uow = uow
        self._hasher = hasher

    async def get_profile(self, user_id: int) -> UserRead:
        return UserRead.model_validate(await self._get_user(user_id))

    async def update_profile(self, user_id: int, data: UserUpdate) -> UserRead:
        user = await self._get_user(user_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        await self._uow.commit()
        return UserRead.model_validate(user)

    async def change_password(self, user_id: int, data: PasswordChange) -> None:
        user = await self._get_user(user_id)
        if not self._hasher.verify(data.current_password, user.hashed_password):
            raise WrongPasswordError
        user.hashed_password = self._hasher.hash(data.new_password)
        await self._uow.commit()

    async def _get_user(self, user_id: int) -> User:
        user = await self._users.get(user_id)
        if user is None:
            raise UserNotFoundError
        return user
