"""Расчёт цены сборки. Чистые функции без зависимостей от БД — используются
каталогом сборок, конфигуратором, корзиной и заказами."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

ZERO = Decimal("0.00")


@dataclass(frozen=True, slots=True)
class BuildPrice:
    components_price: Decimal
    assembly_fee: Decimal
    total_price: Decimal


def calculate_build_price(lines: Iterable[tuple[Decimal, int]], assembly_fee: Decimal) -> BuildPrice:
    """lines — пары (цена комплектующей, количество)."""
    components_price = sum((price * quantity for price, quantity in lines), ZERO)
    return BuildPrice(
        components_price=components_price,
        assembly_fee=assembly_fee,
        total_price=components_price + assembly_fee,
    )
