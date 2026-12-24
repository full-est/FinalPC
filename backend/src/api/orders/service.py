from decimal import Decimal

from src.api.builds.pricing import ZERO
from src.api.cart.lines import describe_cart_item
from src.api.cart.repository import AbstractCartRepository
from src.api.orders.exceptions import (
    EmptyCartError,
    OrderCannotBeCancelledError,
    OrderNotFoundError,
    UnavailableItemsError,
)
from src.api.orders.inventory import Inventory, components_for_lines, components_for_order
from src.api.orders.repository import AbstractOrderRepository
from src.api.orders.schemas import OrderCreate, OrderRead
from src.api.orders.status import USER_CANCELLABLE_STATUSES, change_status, initial_history
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import Order, OrderItem, OrderStatus
from src.schemas.base import Page, PaginationParams


class OrderService:
    """Пользовательская часть заказов: оформление, история, отмена."""

    def __init__(
        self,
        orders: AbstractOrderRepository,
        carts: AbstractCartRepository,
        inventory: Inventory,
        uow: AbstractUnitOfWork,
        assembly_fee: Decimal,
    ) -> None:
        self._orders = orders
        self._carts = carts
        self._inventory = inventory
        self._uow = uow
        self._assembly_fee = assembly_fee

    async def checkout(self, user_id: int, data: OrderCreate) -> OrderRead:
        """Оформить заказ из корзины. Всё в одной транзакции: проверка и списание
        остатков (под блокировкой строк), создание заказа, очистка корзины."""
        cart = await self._carts.get_by_user(user_id)
        if cart is None or not cart.items:
            raise EmptyCartError

        lines = [describe_cart_item(item, self._assembly_fee) for item in cart.items]
        if inactive := [line.title for line in lines if not line.is_active]:
            raise UnavailableItemsError(details={"items": inactive})

        await self._inventory.reserve(components_for_lines(lines))

        order = Order(
            user_id=user_id,
            status=OrderStatus.NEW,
            total_price=sum((line.line_total for line in lines), ZERO),
            contact_name=data.contact_name,
            contact_phone=data.contact_phone,
            delivery_address=data.delivery_address,
            comment=data.comment,
            status_history=initial_history(created_by_id=user_id),
            items=[
                OrderItem(
                    component_id=item.component_id,
                    build_id=item.build_id,
                    title=line.title,
                    unit_price=line.unit_price,
                    quantity=line.quantity,
                    composition=line.composition,
                )
                for item, line in zip(cart.items, lines, strict=True)
            ],
        )
        await self._orders.add(order)
        await self._carts.clear(cart)
        await self._uow.commit()
        return await self.get_order(user_id, order.id)

    async def list_orders(self, user_id: int, pagination: PaginationParams) -> Page[OrderRead]:
        orders, total = await self._orders.list_for_user(user_id, pagination.limit, pagination.offset)
        return Page[OrderRead](
            items=[OrderRead.model_validate(o) for o in orders],
            total=total,
            limit=pagination.limit,
            offset=pagination.offset,
        )

    async def get_order(self, user_id: int, order_id: int) -> OrderRead:
        return OrderRead.model_validate(await self._get_own_order(user_id, order_id))

    async def cancel_order(self, user_id: int, order_id: int) -> OrderRead:
        order = await self._get_own_order(user_id, order_id)
        if order.status not in USER_CANCELLABLE_STATUSES:
            raise OrderCannotBeCancelledError(details={"status": order.status})

        await self._inventory.release(components_for_order(order))
        change_status(order, OrderStatus.CANCELLED, changed_by_id=user_id)
        await self._uow.commit()
        return await self.get_order(user_id, order_id)

    async def _get_own_order(self, user_id: int, order_id: int) -> Order:
        order = await self._orders.get_for_user(order_id, user_id)
        if order is None:
            raise OrderNotFoundError
        return order
