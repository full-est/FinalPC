from abc import ABC, abstractmethod

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from src.api.orders.schemas import OrderFilters
from src.core.models import Order, OrderStatus, OrderStatusHistory
from src.repositories.abstract import AbstractRepository
from src.repositories.sqlalchemy_repository import SQLAlchemyRepository


def order_load_options() -> tuple[LoaderOption, ...]:
    """Позиции и история статусов (с автором каждой смены)."""
    return (
        selectinload(Order.items),
        selectinload(Order.status_history).selectinload(OrderStatusHistory.changed_by),
    )


class AbstractOrderRepository(AbstractRepository[Order], ABC):
    @abstractmethod
    async def summary(self) -> dict: ...

    @abstractmethod
    async def get_for_user(self, order_id: int, user_id: int) -> Order | None: ...

    @abstractmethod
    async def list_for_user(self, user_id: int, limit: int, offset: int) -> tuple[list[Order], int]: ...

    @abstractmethod
    async def get_detailed(self, order_id: int) -> Order | None:
        """Любой заказ с позициями и историей (для админки)."""

    @abstractmethod
    async def search(self, filters: OrderFilters) -> tuple[list[Order], int]:
        """Все заказы по фильтрам + общее количество (для админки)."""


class OrderRepository(SQLAlchemyRepository[Order], AbstractOrderRepository):
    model = Order

    async def summary(self) -> dict:
        processing = (OrderStatus.CONFIRMED, OrderStatus.ASSEMBLING, OrderStatus.SHIPPED)
        result = await self._session.execute(select(
            func.count(Order.id).label("total"),
            func.count().filter(Order.status == OrderStatus.NEW).label("new"),
            func.count().filter(Order.status.in_(processing)).label("in_progress"),
            func.coalesce(func.sum(Order.total_price).filter(Order.status == OrderStatus.COMPLETED), 0).label("revenue"),
        ))
        return dict(result.mappings().one())

    async def get_for_user(self, order_id: int, user_id: int) -> Order | None:
        # populate_existing — чтобы после изменения подтянуть свежую историю со связями.
        return await self._session.scalar(
            select(Order)
            .where(Order.id == order_id, Order.user_id == user_id)
            .options(*order_load_options())
            .execution_options(populate_existing=True)
        )

    async def list_for_user(self, user_id: int, limit: int, offset: int) -> tuple[list[Order], int]:
        total = await self._session.scalar(select(func.count()).select_from(Order).where(Order.user_id == user_id))
        result = await self._session.scalars(
            select(Order)
            .where(Order.user_id == user_id)
            .options(*order_load_options())
            .order_by(Order.created_at.desc(), Order.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result), total or 0

    async def get_detailed(self, order_id: int) -> Order | None:
        return await self._session.scalar(
            select(Order)
            .where(Order.id == order_id)
            .options(*order_load_options())
            .execution_options(populate_existing=True)
        )

    async def search(self, filters: OrderFilters) -> tuple[list[Order], int]:
        stmt = select(Order)
        if filters.search:
            q = filters.search.strip()
            stmt = stmt.where(or_(
                cast(Order.id, String).contains(q, autoescape=True),
                Order.contact_name.icontains(q, autoescape=True),
                Order.contact_phone.contains(q, autoescape=True),
            ))
        if filters.status is not None:
            stmt = stmt.where(Order.status == filters.status)
        if filters.user_id is not None:
            stmt = stmt.where(Order.user_id == filters.user_id)
        if filters.created_from is not None:
            stmt = stmt.where(Order.created_at >= filters.created_from)
        if filters.created_to is not None:
            stmt = stmt.where(Order.created_at <= filters.created_to)

        total = await self._session.scalar(select(func.count()).select_from(stmt.subquery()))
        result = await self._session.scalars(
            stmt.options(*order_load_options())
            .order_by(Order.created_at.desc(), Order.id.desc())
            .limit(filters.limit)
            .offset(filters.offset)
        )
        return list(result), total or 0
