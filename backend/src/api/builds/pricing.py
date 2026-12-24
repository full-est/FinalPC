"""Расчёт цены сборки. Чистые функции без зависимостей от БД — используются
каталогом сборок, конфигуратором, корзиной и заказами."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

ZERO = Decimal("0.00")


@dataclass(frozen=True, slots=True)
class BuildPrice:
    components_price: Decimal
    total_price: Decimal


def calculate_build_price(lines: Iterable[tuple[Decimal, int]], *, sale_price: Decimal | None = None) -> BuildPrice:
    """lines — пары (цена комплектующей, количество)."""
    components_price = sum((price * quantity for price, quantity in lines), ZERO)
    return BuildPrice(
        components_price=components_price,
        total_price=sale_price if sale_price is not None else components_price,
    )
