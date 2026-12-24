from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.api.admin.builds.schemas import PresetBuildUpdate
from src.api.admin.catalog.schemas import ComponentUpdate
from src.api.builds.mappers import to_build_read
from src.api.cart.lines import describe_cart_item
from src.api.catalog.schemas import ComponentFilters
from src.api.configurator.compatibility import CompatibilityChecker, Part
from src.api.orders.schemas import OrderItemRead
from src.core.models import Build, BuildComponent, CartItem, Category, Component, Stock
from src.schemas.base import Page


def test_preset_price_and_private_cost_snapshot() -> None:
    ram = Component(
        id=1, category_id=1, name="DDR5", brand="Test", price=Decimal("10.50"),
        cost_price=Decimal("7.50"), is_active=True, specs={"modules": 1},
        category=Category(id=1, name="RAM", slug="ram", max_quantity=4, is_required=True, sort_order=3),
        stock=Stock(quantity=4, low_stock_threshold=4),
    )
    build = Build(
        id=1, name="Preset", is_preset=True, is_published=True, created_at=datetime.now(UTC),
        sale_price=Decimal("19.00"), items=[BuildComponent(component_id=1, component=ram, quantity=2)],
    )
    line = describe_cart_item(CartItem(build=build, component=None, quantity=2))
    assert line.unit_cost == Decimal("15.00")
    assert line.line_total == Decimal("38.00")
    assert "cost" not in str(line.composition)
    public = to_build_read(build).model_dump(mode="json")
    assert public["price"] == "19.00"
    part = public["items"][0]["component"]
    assert part["is_low_stock"] and part["category_id"] == 1
    assert "cost_price" not in part
    assert "unit_cost" not in OrderItemRead.model_fields
    ram.cost_price = None
    assert describe_cart_item(CartItem(build=build, component=None, quantity=1)).unit_cost is None
    assert line.unit_cost == Decimal("15.00")
    build.sale_price = None
    assert to_build_read(build).price == Decimal("21.00")


def test_nullable_price_overrides() -> None:
    assert PresetBuildUpdate().changes() == {}
    assert PresetBuildUpdate(sale_price=None).changes() == {"sale_price": None}
    assert ComponentUpdate(cost_price=None).changes() == {"cost_price": None}
    with pytest.raises(ValidationError):
        ComponentUpdate(low_stock_threshold=-1)
    with pytest.raises(ValidationError):
        PresetBuildUpdate(sale_price=Decimal("-1"))


def test_page_contract() -> None:
    query = ComponentFilters(page=2, size=12)
    assert (query.limit, query.offset) == (12, 12)
    page = Page[int](items=[], total=25, limit=query.limit, offset=query.offset)
    assert (page.page, page.size, page.pages) == (2, 12, 3)


def test_category_rules_and_spec_aliases() -> None:
    report = CompatibilityChecker().check(
        [
            Part(1, "Board", "motherboard", {"ram_slots": 2, "form_factor": "ATX"}),
            Part(2, "Kit", "ram", {"modules": 2}),
            Part(3, "Kit", "ram", {"modules": 1}),
            Part(4, "Case", "case", {"form_factors": ["mATX"]}),
        ],
        required=frozenset({"storage"}), limits={"ram": 1},
    )
    assert report.missing_categories == ["storage"]
    assert {issue.code for issue in report.issues} == {
        "too_many_parts", "not_enough_memory_slots", "form_factor_mismatch",
    }
