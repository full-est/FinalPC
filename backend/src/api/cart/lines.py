"""Общее описание позиции корзины: цена, наличие и потребность в складских остатках.
Используется корзиной (отображение) и заказами (оформление)."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from src.api.builds.mappers import build_price, is_build_available
from src.core.models import CartItem


@dataclass(frozen=True, slots=True)
class CartLine:
    title: str
    unit_cost: Decimal | None
    unit_price: Decimal
    quantity: int
    # component_id -> сколько штук нужно на ОДНУ единицу позиции
    components_per_unit: dict[int, int]
    is_active: bool
    is_available: bool
    # Снимок состава сборки для заказа (None для отдельной комплектующей)
    composition: list[dict[str, Any]] | None

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


def describe_cart_item(item: CartItem) -> CartLine:
    """Требует загруженных component/build с их комплектующими и остатками."""
    if item.component is not None:
        component = item.component
        return CartLine(
            title=component.name,
            unit_cost=component.cost_price,
            unit_price=component.price,
            quantity=item.quantity,
            components_per_unit={component.id: 1},
            is_active=component.is_active,
            is_available=component.is_active and component.stock_quantity >= item.quantity,
            composition=None,
        )

    build = item.build
    if build is None:  # защищено CHECK-ограничением в БД
        raise ValueError(f"CartItem {item.id} has neither component nor build")

    costs = [(part.component.cost_price, part.quantity) for part in build.items]
    unit_cost = None if any(cost is None for cost, _ in costs) else sum(
        (cost * qty for cost, qty in costs if cost is not None), Decimal("0.00")
    )
    return CartLine(
        title=build.name,
        unit_cost=unit_cost,
        unit_price=build_price(build).total_price,
        quantity=item.quantity,
        components_per_unit={bc.component_id: bc.quantity for bc in build.items},
        is_active=bool(build.items) and all(bc.component.is_active for bc in build.items),
        is_available=is_build_available(build, item.quantity),
        composition=[
            {
                "component_id": bc.component_id,
                "name": bc.component.name,
                "unit_price": str(bc.component.price),
                "quantity": bc.quantity,
            }
            for bc in build.items
        ],
    )
