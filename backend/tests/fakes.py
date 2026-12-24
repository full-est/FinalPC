"""In-memory реализации абстракций. Позволяют тестировать сервисы и роутеры без БД."""

from datetime import UTC, datetime
from itertools import count

from src.api.users.repository import AbstractUserRepository
from src.api.users.schemas import UserFilters
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import User, UserRole


class FakeUnitOfWork(AbstractUnitOfWork):
    def __init__(self) -> None:
        self.commits = 0
        self.rollbacks = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


class InMemoryUserRepository(AbstractUserRepository):
    def __init__(self) -> None:
        self.users: dict[int, User] = {}
        self._ids = count(1)

    async def get(self, id_: int) -> User | None:
        return self.users.get(id_)

    async def get_by_email(self, email: str) -> User | None:
        return next((u for u in self.users.values() if u.email == email), None)

    async def add(self, obj: User) -> User:
        # Эмулируем то, что в реальности проставляет БД.
        obj.id = next(self._ids)
        obj.created_at = obj.updated_at = datetime.now(UTC)
        obj.role = obj.role or UserRole.USER
        obj.is_active = True if obj.is_active is None else obj.is_active
        self.users[obj.id] = obj
        return obj

    async def search(self, filters: UserFilters) -> tuple[list[User], int]:
        found = [
            u
            for u in self.users.values()
            if (filters.role is None or u.role == filters.role)
            and (filters.is_active is None or u.is_active == filters.is_active)
            and (not filters.search or filters.search.lower() in u.email)
        ]
        return found[filters.offset : filters.offset + filters.limit], len(found)

    async def delete(self, obj: User) -> None:
        self.users.pop(obj.id, None)
