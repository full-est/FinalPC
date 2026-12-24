from src.api.admin.orders.exceptions import InvalidStatusTransitionError
from src.api.admin.orders.schemas import AdminOrderRead, AdminOrderUpdate, OrderStatusUpdate, OrderSummary
from src.api.orders.exceptions import OrderNotFoundError
from src.api.orders.inventory import Inventory, components_for_order
from src.api.orders.repository import AbstractOrderRepository
from src.api.orders.schemas import OrderFilters
from src.api.orders.status import ORDER_STATUS_TRANSITIONS, can_transition, change_status
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import Order, OrderStatus
from src.schemas.base import Page


class AdminOrderService:
    """Все заказы магазина, смена статуса (с записью в историю) и комментарий магазина."""

    def __init__(self, orders: AbstractOrderRepository, inventory: Inventory, uow: AbstractUnitOfWork) -> None:
        self._orders = orders
        self._inventory = inventory
        self._uow = uow

    async def summary(self) -> OrderSummary:
        return OrderSummary.model_validate(await self._orders.summary())

    async def list_orders(self, filters: OrderFilters) -> Page[AdminOrderRead]:
        orders, total = await self._orders.search(filters)
        return Page[AdminOrderRead](
            items=[AdminOrderRead.model_validate(o) for o in orders],
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    async def get_order(self, order_id: int) -> AdminOrderRead:
        return AdminOrderRead.model_validate(await self._get_order(order_id))

    async def change_status(self, admin_id: int, order_id: int, data: OrderStatusUpdate) -> AdminOrderRead:
        order = await self._get_order(order_id)
        if not can_transition(order.status, data.status):
            raise InvalidStatusTransitionError(
                details={
                    "current": order.status,
                    "requested": data.status,
                    "allowed": sorted(ORDER_STATUS_TRANSITIONS[order.status]),
                }
            )

        if data.status is OrderStatus.CANCELLED:
            await self._inventory.release(components_for_order(order))
        change_status(order, data.status, changed_by_id=admin_id, comment=data.comment)
        await self._uow.commit()
        return await self.get_order(order_id)

    async def update_order(self, order_id: int, data: AdminOrderUpdate) -> AdminOrderRead:
        order = await self._get_order(order_id)
        for field, value in data.changes().items():
            setattr(order, field, value)
        await self._uow.commit()
        return await self.get_order(order_id)

    async def _get_order(self, order_id: int) -> Order:
        order = await self._orders.get_detailed(order_id)
        if order is None:
            raise OrderNotFoundError
        return order
