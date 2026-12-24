from decimal import Decimal

from src.api.builds.pricing import calculate_build_price


def test_calculate_build_price() -> None:
    price = calculate_build_price([(Decimal("10000.00"), 1), (Decimal("4500.50"), 2)], Decimal("2000.00"))
    assert price.components_price == Decimal("19001.00")
    assert price.assembly_fee == Decimal("2000.00")
    assert price.total_price == Decimal("21001.00")


def test_empty_build_costs_only_assembly() -> None:
    price = calculate_build_price([], Decimal("2000.00"))
    assert price.components_price == Decimal("0.00")
    assert price.total_price == Decimal("2000.00")
