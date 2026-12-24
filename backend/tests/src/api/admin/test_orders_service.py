from collections.abc import Collection
from datetime import UTC, datetime
from decimal import Decimal
from itertools import count

import pytest

from src.api.admin.orders.exceptions import InvalidStatusTransitionError
from src.api.admin.orders.schemas import AdminOrderUpdate, OrderStatusUpdate
from src.api.admin.orders.service import AdminOrderService
from src.api.catalog.repository import AbstractStockRepository
from src.api.orders.inventory import Inventory
from src.api.orders.repository import AbstractOrderRepository
from src.api.orders.schemas import OrderFilters
from src.api.orders.status import initial_history
from src.core.models import Order, OrderItem, OrderStatus, Stock, User, UserRole
from tests.fakes import FakeUnitOfWork

ADMIN = User(id=100, email="admin@example.com", role=UserRole.ADMIN)
CUSTOMER_ID = 1


class InMemoryStockRepository(AbstractStockRepository):
    def __init__(self, stocks: dict[int, int]) -> None:
        self.stocks = {cid: Stock(component_id=cid, quantity=q) for cid, q in stocks.items()}

    async def lock_many(self, component_ids: Collection[int]) -> dict[int, Stock]:
        return {cid: self.stocks[cid] for cid in component_ids if cid in self.stocks}

    async def add(self, stock: Stock) -> Stock:
        self.stocks[stock.component_id] = stock
        return stock


class InMemoryOrderRepository(AbstractOrderRepository):
    """Эмулирует то, что делает БД: id и время для новых записей истории, автора смены."""

    def __init__(self, orders: list[Order]) -> None:
        self.orders = {o.id: o for o in orders}
        self._history_ids = count(1)

    async def summary(self) -> dict:
        raise NotImplementedError

    async def get_detailed(self, order_id: int) -> Order | None:
        order = self.orders.get(order_id)
        if order is not None:
            for entry in order.status_history:
                entry.id = entry.id or next(self._history_ids)
                entry.created_at = entry.created_at or datetime.now(UTC)
                entry.changed_by = ADMIN if entry.changed_by_id == ADMIN.id else None
        return order

    async def get(self, id_: int) -> Order | None:
        return self.orders.get(id_)

    async def get_for_user(self, order_id: int, user_id: int) -> Order | None:
        raise NotImplementedError

    async def list_for_user(self, user_id: int, limit: int, offset: int) -> tuple[list[Order], int]:
        raise NotImplementedError

    async def search(self, filters: OrderFilters) -> tuple[list[Order], int]:
        raise NotImplementedError

    async def add(self, obj: Order) -> Order:
        raise NotImplementedError

    async def delete(self, obj: Order) -> None:
        raise NotImplementedError


def make_order(status: OrderStatus = OrderStatus.NEW) -> Order:
    now = datetime.now(UTC)
    return Order(
        id=1,
        user_id=CUSTOMER_ID,
        status=status,
        total_price=Decimal("10000.00"),
        contact_name="Ivan",
        contact_phone="+79990000000",
        delivery_address="Moscow",
        comment=None,
        admin_comment=None,
        created_at=now,
        updated_at=now,
        items=[OrderItem(id=1, component_id=10, title="RAM", unit_price=Decimal("5000.00"), quantity=2)],
        status_history=initial_history(created_by_id=CUSTOMER_ID),
    )


@pytest.fixture
def stock() -> InMemoryStockRepository:
    return InMemoryStockRepository({10: 3})


def make_service(order: Order, stock: InMemoryStockRepository, uow: FakeUnitOfWork) -> AdminOrderService:
    return AdminOrderService(InMemoryOrderRepository([order]), Inventory(stock), uow)


async def test_status_change_is_recorded_with_author_and_comment(
    stock: InMemoryStockRepository, uow: FakeUnitOfWork
) -> None:
    service = make_service(make_order(), stock, uow)

    result = await service.change_status(ADMIN.id, 1, OrderStatusUpdate(status=OrderStatus.CONFIRMED, comment="ok"))

    assert result.status is OrderStatus.CONFIRMED
    assert [(e.from_status, e.to_status) for e in result.status_history] == [
        (None, OrderStatus.NEW),
        (OrderStatus.NEW, OrderStatus.CONFIRMED),
    ]
    last = result.status_history[-1]
    assert last.comment == "ok"
    assert last.changed_by is not None and last.changed_by.email == ADMIN.email
    assert result.allowed_statuses == [OrderStatus.ASSEMBLING, OrderStatus.CANCELLED]
    assert uow.commits == 1


async def test_admin_cancel_returns_stock(stock: InMemoryStockRepository, uow: FakeUnitOfWork) -> None:
    service = make_service(make_order(OrderStatus.ASSEMBLING), stock, uow)

    result = await service.change_status(
        ADMIN.id, 1, OrderStatusUpdate(status=OrderStatus.CANCELLED, comment="нет в наличии")
    )

    assert result.status is OrderStatus.CANCELLED
    assert result.status_history[-1].comment == "нет в наличии"
    assert stock.stocks[10].quantity == 5  # 3 + 2 из заказа


async def test_invalid_transition_is_not_recorded(stock: InMemoryStockRepository, uow: FakeUnitOfWork) -> None:
    order = make_order()
    service = make_service(order, stock, uow)

    with pytest.raises(InvalidStatusTransitionError):
        await service.change_status(ADMIN.id, 1, OrderStatusUpdate(status=OrderStatus.SHIPPED))

    assert order.status is OrderStatus.NEW
    assert len(order.status_history) == 1
    assert uow.commits == 0


async def test_admin_comment_update_and_clear(stock: InMemoryStockRepository, uow: FakeUnitOfWork) -> None:
    service = make_service(make_order(), stock, uow)

    result = await service.update_order(1, AdminOrderUpdate(admin_comment="Трек: RA123456789RU"))
    assert result.admin_comment == "Трек: RA123456789RU"

    result = await service.update_order(1, AdminOrderUpdate(admin_comment=None))
    assert result.admin_comment is None
