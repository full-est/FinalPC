from typing import Annotated

from fastapi import APIRouter, Query, status

from src.api.auth.dependencies import CurrentUser
from src.api.orders.dependencies import OrderServiceDep
from src.api.orders.schemas import OrderCreate, OrderRead
from src.schemas.base import Page, PaginationParams

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
async def checkout(data: OrderCreate, user: CurrentUser, service: OrderServiceDep) -> OrderRead:
    """Оформить заказ из текущей корзины."""
    return await service.checkout(user.id, data)


@router.get("", response_model=Page[OrderRead])
async def list_orders(
    pagination: Annotated[PaginationParams, Query()],
    user: CurrentUser,
    service: OrderServiceDep,
) -> Page[OrderRead]:
    return await service.list_orders(user.id, pagination)


@router.get("/{order_id}", response_model=OrderRead)
async def get_order(order_id: int, user: CurrentUser, service: OrderServiceDep) -> OrderRead:
    return await service.get_order(user.id, order_id)


@router.post("/{order_id}/cancel", response_model=OrderRead)
async def cancel_order(order_id: int, user: CurrentUser, service: OrderServiceDep) -> OrderRead:
    return await service.cancel_order(user.id, order_id)
