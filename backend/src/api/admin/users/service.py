from src.api.admin.users.exceptions import CannotModifySelfError
from src.api.admin.users.schemas import AdminUserRead, AdminUserUpdate
from src.api.users.exceptions import UserNotFoundError
from src.api.users.repository import AbstractUserRepository
from src.api.users.schemas import UserFilters
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import User, UserRole
from src.schemas.base import Page


class AdminUserService:
    """Просмотр пользователей, назначение ролей и блокировка."""

    def __init__(self, users: AbstractUserRepository, uow: AbstractUnitOfWork) -> None:
        self._users = users
        self._uow = uow

    async def list_users(self, filters: UserFilters) -> Page[AdminUserRead]:
        users, total = await self._users.search(filters)
        return Page[AdminUserRead](
            items=[AdminUserRead.model_validate(u) for u in users],
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    async def get_user(self, user_id: int) -> AdminUserRead:
        return AdminUserRead.model_validate(await self._get_user(user_id))

    async def update_user(self, admin_id: int, user_id: int, data: AdminUserUpdate) -> AdminUserRead:
        user = await self._get_user(user_id)
        changes = data.changes()
        # Защита от ситуации, когда в системе не остаётся ни одного администратора.
        if user_id == admin_id and (changes.get("role", UserRole.ADMIN) is not UserRole.ADMIN or changes.get("is_active") is False):
            raise CannotModifySelfError

        for field, value in changes.items():
            setattr(user, field, value)
        await self._uow.commit()
        return AdminUserRead.model_validate(user)

    async def _get_user(self, user_id: int) -> User:
        user = await self._users.get(user_id)
        if user is None:
            raise UserNotFoundError
        return user
