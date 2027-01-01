from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from src.api.catalog.dependencies import get_category_repository, get_component_repository

URL = "/configurator/check"


@pytest.fixture(autouse=True)
def catalog(app: FastAPI) -> None:
    categories = [
        SimpleNamespace(id=i, name=slug, slug=slug, max_quantity=1, sort_order=i, is_required=True)
        for i, slug in enumerate(("cpu", "case", "motherboard", "psu", "ram", "storage"), 1)
    ]
    cpu = SimpleNamespace(
        id=1, name="Ryzen 5 5600", price=Decimal("9990.00"), brand="AMD",
        category=categories[0], category_id=1, is_active=True, is_low_stock=False,
        stock_quantity=24, image_url=None, specs={"tdp": 65, "socket": "AM4"},
    )
    components = AsyncMock()
    components.get_many_detailed.side_effect = lambda ids: [cpu] if cpu.id in ids else []
    groups = AsyncMock()
    groups.list_all.return_value = categories
    app.dependency_overrides[get_component_repository] = lambda: components
    app.dependency_overrides[get_category_repository] = lambda: groups


async def test_partial_configuration(client: AsyncClient) -> None:
    """T-1 / FR-3. One CPU is compatible but incomplete."""
    response = await client.post(URL, json={"items": [{"component_id": 1}]})
    assert response.status_code == 200
    data = response.json()
    assert data["compatible"] is True
    assert data["complete"] is False
    assert data["items"][0]["quantity"] == 1
    assert data["missing_categories"] == ["case", "motherboard", "psu", "ram", "storage"]
    assert data["total_price"] == data["components_price"] == "9990.00"
    assert data["power_draw"] == 165


async def test_missing_component(client: AsyncClient) -> None:
    """T-2 / FR-3. Missing IDs prevent partial calculations."""
    response = await client.post(URL, json={"items": [{"component_id": 999999}]})
    assert response.status_code == 404
    assert response.json() == {
        "code": "component_not_found",
        "detail": "Комплектующая не найдена",
        "details": {"component_ids": [999999]},
    }


@pytest.mark.parametrize("items", [[], [{"component_id": 1, "quantity": 0}],
                                   [{"component_id": 1, "quantity": 9}], [{"component_id": 1}] * 2])
async def test_invalid_items(client: AsyncClient, items: list[dict[str, int]]) -> None:
    """T-3 / NFR-3. Reject malformed selections before pricing."""
    response = await client.post(URL, json={"items": items})
    assert response.status_code == 422
