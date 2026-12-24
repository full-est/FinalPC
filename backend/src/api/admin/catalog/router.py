from typing import Annotated

from fastapi import APIRouter, Query, status

from src.api.admin.catalog.dependencies import AdminCatalogServiceDep
from src.api.admin.catalog.schemas import (
    AdminComponentRead,
    CategoryCreate,
    CategoryUpdate,
    ComponentCreate,
    ComponentUpdate,
    StockAdjust,
    StockRead,
    StockSet,
)
from src.api.catalog.schemas import CategoryRead, ComponentAdminFilters
from src.schemas.base import Page

router = APIRouter(tags=["Admin: Catalog"])


# --- Категории ---


@router.get("/categories", response_model=list[CategoryRead])
async def list_categories(service: AdminCatalogServiceDep) -> list[CategoryRead]:
    return await service.list_categories()


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
async def create_category(data: CategoryCreate, service: AdminCatalogServiceDep) -> CategoryRead:
    return await service.create_category(data)


@router.patch("/categories/{category_id}", response_model=CategoryRead)
async def update_category(category_id: int, data: CategoryUpdate, service: AdminCatalogServiceDep) -> CategoryRead:
    return await service.update_category(category_id, data)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: int, service: AdminCatalogServiceDep) -> None:
    await service.delete_category(category_id)


# --- Комплектующие ---


@router.get("/components", response_model=Page[AdminComponentRead])
async def list_components(
    filters: Annotated[ComponentAdminFilters, Query()], service: AdminCatalogServiceDep
) -> Page[AdminComponentRead]:
    return await service.list_components(filters)


@router.post("/components", response_model=AdminComponentRead, status_code=status.HTTP_201_CREATED)
async def create_component(data: ComponentCreate, service: AdminCatalogServiceDep) -> AdminComponentRead:
    return await service.create_component(data)


@router.get("/components/{component_id}", response_model=AdminComponentRead)
async def get_component(component_id: int, service: AdminCatalogServiceDep) -> AdminComponentRead:
    return await service.get_component(component_id)


@router.patch("/components/{component_id}", response_model=AdminComponentRead)
async def update_component(
    component_id: int, data: ComponentUpdate, service: AdminCatalogServiceDep
) -> AdminComponentRead:
    return await service.update_component(component_id, data)


@router.delete("/components/{component_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_component(component_id: int, service: AdminCatalogServiceDep) -> None:
    await service.delete_component(component_id)


# --- Склад ---


@router.put("/components/{component_id}/stock", response_model=StockRead)
async def set_stock(component_id: int, data: StockSet, service: AdminCatalogServiceDep) -> StockRead:
    """Установить остаток (инвентаризация)."""
    return await service.set_stock(component_id, data.quantity)


@router.post("/components/{component_id}/stock/adjust", response_model=StockRead)
async def adjust_stock(component_id: int, data: StockAdjust, service: AdminCatalogServiceDep) -> StockRead:
    """Изменить остаток на delta (приход / списание)."""
    return await service.adjust_stock(component_id, data.delta)
