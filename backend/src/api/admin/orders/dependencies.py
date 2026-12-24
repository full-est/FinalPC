from typing import Annotated

from fastapi import Depends

from src.api.admin.orders.service import AdminOrderService
from src.api.orders.dependencies import InventoryDep, OrderRepositoryDep
from src.core.database.unit_of_work import UnitOfWorkDep


def get_admin_order_service(
    orders: OrderRepositoryDep, inventory: InventoryDep, uow: UnitOfWorkDep
) -> AdminOrderService:
    return AdminOrderService(orders, inventory, uow)


AdminOrderServiceDep = Annotated[AdminOrderService, Depends(get_admin_order_service)]
