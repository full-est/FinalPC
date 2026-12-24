from decimal import Decimal

import pytest

from src.api.builds.pricing import calculate_build_price


@pytest.mark.parametrize("override", [None, Decimal("18000"), Decimal("0")])
def test_calculate_build_price(override: Decimal | None) -> None:
    price = calculate_build_price([(Decimal("10000.00"), 1), (Decimal("4500.50"), 2)], sale_price=override)
    assert price.components_price == Decimal("19001.00")
    assert price.total_price == (override if override is not None else price.components_price)


def test_empty_build() -> None:
    assert calculate_build_price([]).total_price == Decimal("0.00")
