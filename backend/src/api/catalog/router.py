from typing import Annotated

from fastapi import APIRouter, Query

from src.api.catalog.dependencies import CatalogServiceDep
from src.api.catalog.schemas import CategoryRead, ComponentFilters, ComponentRead, ComponentShort
from src.schemas.base import Page

router = APIRouter(tags=["Catalog"])


@router.get("/categories", response_model=list[CategoryRead])
async def list_categories(service: CatalogServiceDep) -> list[CategoryRead]:
    return await service.list_categories()


@router.get("/components", response_model=Page[ComponentShort])
async def list_components(
    filters: Annotated[ComponentFilters, Query()],
    service: CatalogServiceDep,
) -> Page[ComponentShort]:
    return await service.list_components(filters)


@router.get("/components/{component_id}", response_model=ComponentRead)
async def get_component(component_id: int, service: CatalogServiceDep) -> ComponentRead:
    return await service.get_component(component_id)
