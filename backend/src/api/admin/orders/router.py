from typing import Annotated

from fastapi import APIRouter, Query

from src.api.admin.orders.dependencies import AdminOrderServiceDep
from src.api.admin.orders.schemas import AdminOrderRead, AdminOrderUpdate, OrderStatusUpdate, OrderSummary
from src.api.auth.dependencies import CurrentAdmin
from src.api.orders.schemas import OrderFilters
from src.schemas.base import Page

router = APIRouter(prefix="/orders", tags=["Admin: Orders"])


@router.get("", response_model=Page[AdminOrderRead])
async def list_orders(
    filters: Annotated[OrderFilters, Query()], service: AdminOrderServiceDep
) -> Page[AdminOrderRead]:
    return await service.list_orders(filters)


@router.get("/summary")
async def order_summary(service: AdminOrderServiceDep) -> OrderSummary:
    return await service.summary()


@router.get("/{order_id}", response_model=AdminOrderRead)
async def get_order(order_id: int, service: AdminOrderServiceDep) -> AdminOrderRead:
    """Заказ с полной историей статусов: кто, когда и с каким комментарием менял статус."""
    return await service.get_order(order_id)


@router.patch("/{order_id}", response_model=AdminOrderRead)
async def update_order(order_id: int, data: AdminOrderUpdate, service: AdminOrderServiceDep) -> AdminOrderRead:
    """Комментарий магазина к заказу (трек-номер и т.п.)."""
    return await service.update_order(order_id, data)


@router.patch("/{order_id}/status", response_model=AdminOrderRead)
async def change_status(
    order_id: int, data: OrderStatusUpdate, admin: CurrentAdmin, service: AdminOrderServiceDep
) -> AdminOrderRead:
    """Сменить статус по правилам жизненного цикла. Смена пишется в историю;
    при отмене остатки возвращаются на склад."""
    return await service.change_status(admin.id, order_id, data)
