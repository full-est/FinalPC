from typing import Annotated

from fastapi import Depends

from src.api.admin.catalog.service import AdminCatalogService
from src.api.builds.dependencies import BuildRepositoryDep
from src.api.catalog.dependencies import CategoryRepositoryDep, ComponentRepositoryDep, StockRepositoryDep
from src.core.database.unit_of_work import UnitOfWorkDep


def get_admin_catalog_service(
    categories: CategoryRepositoryDep,
    components: ComponentRepositoryDep,
    builds: BuildRepositoryDep,
    stock: StockRepositoryDep,
    uow: UnitOfWorkDep,
) -> AdminCatalogService:
    return AdminCatalogService(categories, components, builds, stock, uow)


AdminCatalogServiceDep = Annotated[AdminCatalogService, Depends(get_admin_catalog_service)]
