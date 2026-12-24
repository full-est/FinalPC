from typing import Annotated

from fastapi import Depends

from src.api.builds.dependencies import AssemblyFeeDep
from src.api.cart.dependencies import CartRepositoryDep
from src.api.catalog.dependencies import StockRepositoryDep
from src.api.orders.inventory import Inventory
from src.api.orders.repository import AbstractOrderRepository, OrderRepository
from src.api.orders.service import OrderService
from src.core.database.connection import SessionDep
from src.core.database.unit_of_work import UnitOfWorkDep


def get_order_repository(session: SessionDep) -> AbstractOrderRepository:
    return OrderRepository(session)


OrderRepositoryDep = Annotated[AbstractOrderRepository, Depends(get_order_repository)]


def get_inventory(stock: StockRepositoryDep) -> Inventory:
    return Inventory(stock)


InventoryDep = Annotated[Inventory, Depends(get_inventory)]


def get_order_service(
    orders: OrderRepositoryDep,
    carts: CartRepositoryDep,
    inventory: InventoryDep,
    uow: UnitOfWorkDep,
    assembly_fee: AssemblyFeeDep,
) -> OrderService:
    return OrderService(orders, carts, inventory, uow, assembly_fee)


OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
