from src.api.admin.catalog.exceptions import (
    CategoryInUseError,
    CategorySlugExistsError,
    ComponentInUseError,
    ComponentSkuExistsError,
    NegativeStockError,
    SystemCategoryError,
)
from src.api.admin.catalog.schemas import (
    AdminComponentRead,
    CategoryCreate,
    CategoryUpdate,
    ComponentCreate,
    ComponentUpdate,
    StockRead,
)
from src.api.builds.repository import AbstractBuildRepository
from src.api.catalog.exceptions import CategoryNotFoundError, ComponentNotFoundError
from src.api.catalog.repository import (
    AbstractCategoryRepository,
    AbstractComponentRepository,
    AbstractStockRepository,
)
from src.api.catalog.schemas import CategoryRead, ComponentAdminFilters
from src.api.configurator.compatibility import CategorySlug, REQUIRED_CATEGORIES, SINGLE_INSTANCE_CATEGORIES
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import Category, Component, Stock
from src.schemas.base import Page


class AdminCatalogService:
    """Управление категориями, комплектующими и складскими остатками."""

    def __init__(
        self,
        categories: AbstractCategoryRepository,
        components: AbstractComponentRepository,
        builds: AbstractBuildRepository,
        stock: AbstractStockRepository,
        uow: AbstractUnitOfWork,
    ) -> None:
        self._categories = categories
        self._components = components
        self._builds = builds
        self._stock = stock
        self._uow = uow

    # --- Категории ---

    async def list_categories(self) -> list[CategoryRead]:
        return [CategoryRead.model_validate(c) for c in await self._categories.list_all()]

    async def create_category(self, data: CategoryCreate) -> CategoryRead:
        await self._ensure_category_slug_free(data.slug)
        values = data.model_dump(exclude_none=True)
        values.setdefault("is_required", data.slug in REQUIRED_CATEGORIES)
        if data.slug in SINGLE_INSTANCE_CATEGORIES:
            values.setdefault("max_quantity", 1)
        if data.slug in list(CategorySlug):
            values.setdefault("sort_order", list(CategorySlug).index(data.slug) + 1)
        category = Category(**values)
        await self._categories.add(category)
        await self._uow.commit()
        return CategoryRead.model_validate(category)

    async def update_category(self, category_id: int, data: CategoryUpdate) -> CategoryRead:
        category = await self._get_category(category_id)
        changes = data.changes()
        if "slug" in changes and changes["slug"] != category.slug:
            if category.slug in list(CategorySlug):
                raise SystemCategoryError
            await self._ensure_category_slug_free(changes["slug"])
        for field, value in changes.items():
            setattr(category, field, value)
        await self._uow.commit()
        return CategoryRead.model_validate(category)

    async def delete_category(self, category_id: int) -> None:
        category = await self._get_category(category_id)
        if await self._categories.has_components(category_id):
            raise CategoryInUseError
        await self._categories.delete(category)
        await self._uow.commit()

    # --- Комплектующие ---

    async def list_components(self, filters: ComponentAdminFilters) -> Page[AdminComponentRead]:
        items, total = await self._components.search(filters, is_active=filters.is_active)
        return Page[AdminComponentRead](
            items=[AdminComponentRead.model_validate(c) for c in items],
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    async def get_component(self, component_id: int) -> AdminComponentRead:
        return AdminComponentRead.model_validate(await self._get_component(component_id))

    async def create_component(self, data: ComponentCreate) -> AdminComponentRead:
        await self._get_category(data.category_id)
        await self._ensure_sku_free(data.sku)

        component = Component(**data.model_dump(exclude={"stock_quantity", "low_stock_threshold"}))
        component.stock = Stock(quantity=data.stock_quantity, low_stock_threshold=data.low_stock_threshold)
        await self._components.add(component)
        await self._uow.commit()
        return await self.get_component(component.id)

    async def update_component(self, component_id: int, data: ComponentUpdate) -> AdminComponentRead:
        component = await self._get_component(component_id)
        changes = data.changes()
        if "category_id" in changes and changes["category_id"] != component.category_id:
            await self._get_category(changes["category_id"])
        if "sku" in changes and changes["sku"] != component.sku:
            await self._ensure_sku_free(changes["sku"])

        if "low_stock_threshold" in changes:
            stock = await self._lock_stock(component_id)
            stock.low_stock_threshold = changes.pop("low_stock_threshold")
        for field, value in changes.items():
            setattr(component, field, value)
        await self._uow.commit()
        return await self.get_component(component_id)

    async def delete_component(self, component_id: int) -> None:
        component = await self._get_component(component_id)
        if await self._builds.is_component_used(component_id):
            raise ComponentInUseError
        # Позиции корзин удалятся каскадно, в заказах останется снимок (component_id → NULL).
        await self._components.delete(component)
        await self._uow.commit()

    # --- Склад ---

    async def set_stock(self, component_id: int, quantity: int) -> StockRead:
        stock = await self._lock_stock(component_id)
        stock.quantity = quantity
        await self._uow.commit()
        return StockRead.model_validate(stock)

    async def adjust_stock(self, component_id: int, delta: int) -> StockRead:
        stock = await self._lock_stock(component_id)
        if stock.quantity + delta < 0:
            raise NegativeStockError(details={"available": stock.quantity, "delta": delta})
        stock.quantity += delta
        await self._uow.commit()
        return StockRead.model_validate(stock)

    # --- Вспомогательное ---

    async def _get_category(self, category_id: int) -> Category:
        category = await self._categories.get(category_id)
        if category is None:
            raise CategoryNotFoundError
        return category

    async def _get_component(self, component_id: int) -> Component:
        component = await self._components.get_detailed(component_id)
        if component is None:
            raise ComponentNotFoundError
        return component

    async def _ensure_category_slug_free(self, slug: str) -> None:
        if await self._categories.get_by_slug(slug) is not None:
            raise CategorySlugExistsError

    async def _ensure_sku_free(self, sku: str) -> None:
        if await self._components.get_by_sku(sku) is not None:
            raise ComponentSkuExistsError

    async def _lock_stock(self, component_id: int) -> Stock:
        if await self._components.get(component_id) is None:
            raise ComponentNotFoundError
        stocks = await self._stock.lock_many([component_id])
        if component_id in stocks:
            return stocks[component_id]
        # Строки остатка может не быть, если товар заведён в обход админки.
        return await self._stock.add(Stock(component_id=component_id, quantity=0))
