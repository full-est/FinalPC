import pytest

from src.api.orders.status import (
    ORDER_STATUS_TRANSITIONS,
    USER_CANCELLABLE_STATUSES,
    can_transition,
    change_status,
    initial_history,
)
from src.core.models import Order, OrderStatus


def test_initial_history_records_creation() -> None:
    [entry] = initial_history(created_by_id=7)
    assert (entry.from_status, entry.to_status, entry.changed_by_id) == (None, OrderStatus.NEW, 7)


def test_change_status_appends_history_entry() -> None:
    order = Order(status=OrderStatus.NEW, status_history=initial_history(created_by_id=1))

    change_status(order, OrderStatus.CONFIRMED, changed_by_id=2, comment="оплата получена")

    assert order.status is OrderStatus.CONFIRMED
    last = order.status_history[-1]
    assert (last.from_status, last.to_status, last.changed_by_id, last.comment) == (
        OrderStatus.NEW,
        OrderStatus.CONFIRMED,
        2,
        "оплата получена",
    )
    assert len(order.status_history) == 2


def test_every_status_has_transition_rules() -> None:
    assert set(ORDER_STATUS_TRANSITIONS) == set(OrderStatus)


@pytest.mark.parametrize(
    ("current", "new"),
    [
        (OrderStatus.NEW, OrderStatus.CONFIRMED),
        (OrderStatus.CONFIRMED, OrderStatus.ASSEMBLING),
        (OrderStatus.ASSEMBLING, OrderStatus.SHIPPED),
        (OrderStatus.SHIPPED, OrderStatus.COMPLETED),
        (OrderStatus.ASSEMBLING, OrderStatus.CANCELLED),
    ],
)
def test_allowed_transitions(current: OrderStatus, new: OrderStatus) -> None:
    assert can_transition(current, new)


@pytest.mark.parametrize(
    ("current", "new"),
    [
        (OrderStatus.NEW, OrderStatus.SHIPPED),  # нельзя перепрыгнуть этапы
        (OrderStatus.SHIPPED, OrderStatus.CANCELLED),  # уже отправлен
        (OrderStatus.COMPLETED, OrderStatus.NEW),
        (OrderStatus.CANCELLED, OrderStatus.CONFIRMED),  # отмена окончательна
    ],
)
def test_forbidden_transitions(current: OrderStatus, new: OrderStatus) -> None:
    assert not can_transition(current, new)


def test_user_can_cancel_only_before_assembly() -> None:
    assert USER_CANCELLABLE_STATUSES == {OrderStatus.NEW, OrderStatus.CONFIRMED}
    assert all(can_transition(s, OrderStatus.CANCELLED) for s in USER_CANCELLABLE_STATUSES)
