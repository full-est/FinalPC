from typing import Annotated

from fastapi import Depends

from src.api.catalog.repository import (
    AbstractCategoryRepository,
    AbstractComponentRepository,
    AbstractStockRepository,
    CategoryRepository,
    ComponentRepository,
    StockRepository,
)
from src.api.catalog.service import CatalogService
from src.core.database.connection import SessionDep


def get_category_repository(session: SessionDep) -> AbstractCategoryRepository:
    return CategoryRepository(session)


def get_component_repository(session: SessionDep) -> AbstractComponentRepository:
    return ComponentRepository(session)


def get_stock_repository(session: SessionDep) -> AbstractStockRepository:
    return StockRepository(session)


CategoryRepositoryDep = Annotated[AbstractCategoryRepository, Depends(get_category_repository)]
ComponentRepositoryDep = Annotated[AbstractComponentRepository, Depends(get_component_repository)]
StockRepositoryDep = Annotated[AbstractStockRepository, Depends(get_stock_repository)]


def get_catalog_service(categories: CategoryRepositoryDep, components: ComponentRepositoryDep) -> CatalogService:
    return CatalogService(categories, components)


CatalogServiceDep = Annotated[CatalogService, Depends(get_catalog_service)]
