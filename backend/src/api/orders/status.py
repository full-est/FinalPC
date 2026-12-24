"""Жизненный цикл заказа. Единый источник правил для пользователя и администратора.

Статус заказа меняется только через `change_status` — так каждая смена гарантированно
попадает в историю (order_status_history) в той же транзакции.
"""

from src.core.models import Order, OrderStatus, OrderStatusHistory

ORDER_STATUS_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.NEW: frozenset({OrderStatus.CONFIRMED, OrderStatus.CANCELLED}),
    OrderStatus.CONFIRMED: frozenset({OrderStatus.ASSEMBLING, OrderStatus.CANCELLED}),
    OrderStatus.ASSEMBLING: frozenset({OrderStatus.SHIPPED, OrderStatus.CANCELLED}),
    OrderStatus.SHIPPED: frozenset({OrderStatus.COMPLETED}),
    OrderStatus.COMPLETED: frozenset(),
    OrderStatus.CANCELLED: frozenset(),
}

# Пользователь может отменить заказ сам, пока его не начали собирать.
USER_CANCELLABLE_STATUSES: frozenset[OrderStatus] = frozenset({OrderStatus.NEW, OrderStatus.CONFIRMED})


def can_transition(current: OrderStatus, new: OrderStatus) -> bool:
    return new in ORDER_STATUS_TRANSITIONS[current]


def initial_history(created_by_id: int) -> list[OrderStatusHistory]:
    """История нового заказа: запись о создании (null -> new)."""
    return [OrderStatusHistory(from_status=None, to_status=OrderStatus.NEW, changed_by_id=created_by_id)]


def change_status(order: Order, new_status: OrderStatus, *, changed_by_id: int, comment: str | None = None) -> None:
    """Сменить статус и записать это в историю. Допустимость перехода проверяет вызывающий
    сервис: у пользователя и администратора разные права."""
    order.status_history.append(
        OrderStatusHistory(
            from_status=order.status,
            to_status=new_status,
            changed_by_id=changed_by_id,
            comment=comment,
        )
    )
    order.status = new_status
