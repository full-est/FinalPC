from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import Field

from src.schemas.base import BaseSchema


class CategoryRead(BaseSchema):
    id: int
    slug: str
    name: str


class ComponentShort(BaseSchema):
    id: int
    name: str
    brand: str
    price: Decimal
    image_url: str | None
    category: CategoryRead
    stock_quantity: int


class ComponentRead(ComponentShort):
    sku: str
    description: str | None
    specs: dict[str, Any]


class ComponentSort(StrEnum):
    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    NAME = "name"


class ComponentFilters(BaseSchema):
    """Query-параметры каталога: GET /components?category=cpu&min_price=10000&sort=price_asc"""

    category: str | None = Field(None, description="slug категории")
    brand: str | None = None
    min_price: Decimal | None = Field(None, ge=0)
    max_price: Decimal | None = Field(None, ge=0)
    search: str | None = Field(None, min_length=1, max_length=100)
    in_stock: bool = False
    sort: ComponentSort = ComponentSort.NEWEST
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)


class ComponentAdminFilters(ComponentFilters):
    is_active: bool | None = Field(None, description="None — показывать и активные, и скрытые")
