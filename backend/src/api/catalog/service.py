from src.api.catalog.exceptions import ComponentNotFoundError
from src.api.catalog.repository import AbstractCategoryRepository, AbstractComponentRepository
from src.api.catalog.schemas import CategoryRead, ComponentFilters, ComponentRead, ComponentShort
from src.schemas.base import Page


class CatalogService:
    def __init__(self, categories: AbstractCategoryRepository, components: AbstractComponentRepository) -> None:
        self._categories = categories
        self._components = components

    async def list_categories(self) -> list[CategoryRead]:
        return [CategoryRead.model_validate(c) for c in await self._categories.list_all()]

    async def list_components(self, filters: ComponentFilters) -> Page[ComponentShort]:
        items, total = await self._components.search(filters)
        return Page[ComponentShort](
            items=[ComponentShort.model_validate(c) for c in items],
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    async def get_component(self, component_id: int) -> ComponentRead:
        component = await self._components.get_detailed(component_id)
        if component is None or not component.is_active:
            raise ComponentNotFoundError
        return ComponentRead.model_validate(component)
