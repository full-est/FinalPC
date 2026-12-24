"""Списание и возврат складских остатков по заказам. Используется пользовательскими
заказами (оформление, отмена) и админкой (отмена заказа администратором)."""

from collections import Counter
from collections.abc import Iterable, Mapping

from src.api.cart.lines import CartLine
from src.api.catalog.repository import AbstractStockRepository
from src.api.orders.exceptions import InsufficientStockError
from src.core.models import Order


def components_for_lines(lines: Iterable[CartLine]) -> Counter[int]:
    """Сколько каждой комплектующей нужно, чтобы собрать позиции корзины."""
    required: Counter[int] = Counter()
    for line in lines:
        for component_id, per_unit in line.components_per_unit.items():
            required[component_id] += per_unit * line.quantity
    return required


def components_for_order(order: Order) -> Counter[int]:
    """Сколько комплектующих списал заказ — по снимку, а не по текущему составу сборок."""
    ordered: Counter[int] = Counter()
    for item in order.items:
        if item.composition:
            for part in item.composition:
                ordered[int(part["component_id"])] += int(part["quantity"]) * item.quantity
        elif item.component_id is not None:
            ordered[item.component_id] += item.quantity
    return ordered


class Inventory:
    def __init__(self, stock: AbstractStockRepository) -> None:
        self._stock = stock

    async def reserve(self, required: Mapping[int, int]) -> None:
        stocks = await self._stock.lock_many(required.keys())
        shortages = [
            {
                "component_id": component_id,
                "requested": quantity,
                "available": stocks[component_id].quantity if component_id in stocks else 0,
            }
            for component_id, quantity in required.items()
            if component_id not in stocks or stocks[component_id].quantity < quantity
        ]
        if shortages:
            raise InsufficientStockError(details={"shortages": shortages})

        for component_id, quantity in required.items():
            stocks[component_id].quantity -= quantity

    async def release(self, ordered: Mapping[int, int]) -> None:
        stocks = await self._stock.lock_many(ordered.keys())
        # Если комплектующую удалили из каталога, вернуть её на склад уже некуда.
        for component_id, quantity in ordered.items():
            if component_id in stocks:
                stocks[component_id].quantity += quantity
