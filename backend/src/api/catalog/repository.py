from abc import ABC, abstractmethod
from collections.abc import Collection

from sqlalchemy import Select, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from src.api.catalog.schemas import ComponentAdminFilters, ComponentFilters, ComponentSort
from src.core.models import Category, Component, Stock
from src.repositories.abstract import AbstractRepository
from src.repositories.sqlalchemy_repository import SQLAlchemyRepository


def component_load_options() -> tuple[LoaderOption, ...]:
    """Связи, без которых нельзя отдать карточку товара. Используется и другими репозиториями."""
    return selectinload(Component.category), selectinload(Component.stock)


class AbstractCategoryRepository(AbstractRepository[Category], ABC):
    @abstractmethod
    async def list_all(self) -> list[Category]: ...

    @abstractmethod
    async def get_by_slug(self, slug: str) -> Category | None: ...

    @abstractmethod
    async def has_components(self, category_id: int) -> bool: ...


class CategoryRepository(SQLAlchemyRepository[Category], AbstractCategoryRepository):
    model = Category

    async def list_all(self) -> list[Category]:
        result = await self._session.scalars(select(Category).order_by(Category.sort_order, Category.name, Category.id))
        return list(result)

    async def get_by_slug(self, slug: str) -> Category | None:
        return await self._session.scalar(select(Category).where(Category.slug == slug))

    async def has_components(self, category_id: int) -> bool:
        return bool(await self._session.scalar(select(exists().where(Component.category_id == category_id))))


class AbstractComponentRepository(AbstractRepository[Component], ABC):
    @abstractmethod
    async def search(self, filters: ComponentFilters, *, is_active: bool | None = True) -> tuple[list[Component], int]:
        """Товары по фильтрам + общее количество (для пагинации).
        is_active=None — без фильтра по активности (для админки)."""

    @abstractmethod
    async def get_detailed(self, component_id: int) -> Component | None: ...

    @abstractmethod
    async def get_many_detailed(self, component_ids: Collection[int]) -> list[Component]: ...

    @abstractmethod
    async def get_by_sku(self, sku: str) -> Component | None: ...


class ComponentRepository(SQLAlchemyRepository[Component], AbstractComponentRepository):
    model = Component

    _SORTING = {
        ComponentSort.NEWEST: Component.created_at.desc(),
        ComponentSort.PRICE_ASC: Component.price.asc(),
        ComponentSort.PRICE_DESC: Component.price.desc(),
        ComponentSort.NAME: Component.name.asc(),
    }

    async def search(self, filters: ComponentFilters, *, is_active: bool | None = True) -> tuple[list[Component], int]:
        stmt = select(Component)
        if is_active is not None:
            stmt = stmt.where(Component.is_active.is_(is_active))
        stmt = self._apply_filters(stmt, filters)

        total = await self._session.scalar(select(func.count()).select_from(stmt.subquery()))
        result = await self._session.scalars(
            stmt.options(*component_load_options())
            .order_by(self._SORTING[filters.sort], Component.id)
            .limit(filters.limit)
            .offset(filters.offset)
        )
        return list(result), total or 0

    async def get_detailed(self, component_id: int) -> Component | None:
        # populate_existing — чтобы после создания/изменения подтянуть свежие связи.
        return await self._session.scalar(
            select(Component)
            .where(Component.id == component_id)
            .options(*component_load_options())
            .execution_options(populate_existing=True)
        )

    async def get_many_detailed(self, component_ids: Collection[int]) -> list[Component]:
        if not component_ids:
            return []
        result = await self._session.scalars(
            select(Component).where(Component.id.in_(component_ids)).options(*component_load_options())
        )
        return list(result)

    async def get_by_sku(self, sku: str) -> Component | None:
        return await self._session.scalar(select(Component).where(Component.sku == sku))

    @staticmethod
    def _apply_filters(stmt: Select[tuple[Component]], filters: ComponentFilters) -> Select[tuple[Component]]:
        if filters.category:
            stmt = stmt.join(Component.category).where(Category.slug == filters.category)
        if filters.brand:
            brands = [brand.strip().lower() for brand in filters.brand.split(",") if brand.strip()]
            stmt = stmt.where(func.lower(Component.brand).in_(brands))
        if filters.min_price is not None:
            stmt = stmt.where(Component.price >= filters.min_price)
        if filters.max_price is not None:
            stmt = stmt.where(Component.price <= filters.max_price)
        if filters.search:
            stmt = stmt.where(or_(
                Component.name.icontains(filters.search, autoescape=True),
                Component.brand.icontains(filters.search, autoescape=True),
                Component.sku.icontains(filters.search, autoescape=True),
            ))
        if filters.in_stock:
            stmt = stmt.join(Component.stock).where(Stock.quantity > 0)
        if isinstance(filters, ComponentAdminFilters) and filters.low_stock:
            stmt = stmt.where(~Component.stock.has(Stock.quantity > Stock.low_stock_threshold))
        return stmt


class AbstractStockRepository(ABC):
    @abstractmethod
    async def lock_many(self, component_ids: Collection[int]) -> dict[int, Stock]:
        """Остатки с блокировкой строк до конца транзакции (SELECT ... FOR UPDATE)."""

    @abstractmethod
    async def add(self, stock: Stock) -> Stock: ...


class StockRepository(AbstractStockRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, stock: Stock) -> Stock:
        self._session.add(stock)
        await self._session.flush()
        return stock

    async def lock_many(self, component_ids: Collection[int]) -> dict[int, Stock]:
        if not component_ids:
            return {}
        # Сортировка по id — единый порядок захвата блокировок, защита от дедлоков.
        result = await self._session.scalars(
            select(Stock)
            .where(Stock.component_id.in_(component_ids))
            .order_by(Stock.component_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return {stock.component_id: stock for stock in result}
