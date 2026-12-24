from abc import ABC, abstractmethod

from sqlalchemy import func, select

from src.api.users.schemas import UserFilters
from src.core.models import User
from src.repositories.abstract import AbstractRepository
from src.repositories.sqlalchemy_repository import SQLAlchemyRepository


class AbstractUserRepository(AbstractRepository[User], ABC):
    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def search(self, filters: UserFilters) -> tuple[list[User], int]:
        """Пользователи по фильтрам + общее количество (для админки)."""


class UserRepository(SQLAlchemyRepository[User], AbstractUserRepository):
    model = User

    async def get_by_email(self, email: str) -> User | None:
        return await self._session.scalar(select(User).where(User.email == email))

    async def search(self, filters: UserFilters) -> tuple[list[User], int]:
        stmt = select(User)
        if filters.search:
            pattern = f"%{filters.search}%"
            stmt = stmt.where(User.email.ilike(pattern) | User.full_name.ilike(pattern))
        if filters.role is not None:
            stmt = stmt.where(User.role == filters.role)
        if filters.is_active is not None:
            stmt = stmt.where(User.is_active.is_(filters.is_active))

        total = await self._session.scalar(select(func.count()).select_from(stmt.subquery()))
        result = await self._session.scalars(
            stmt.order_by(User.created_at.desc(), User.id.desc()).limit(filters.limit).offset(filters.offset)
        )
        return list(result), total or 0
