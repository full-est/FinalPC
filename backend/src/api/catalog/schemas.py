from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import Field

from src.schemas.base import BaseSchema, PaginationParams


class CategoryRead(BaseSchema):
    id: int
    is_required: bool
    max_quantity: int
    sort_order: int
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
    category_id: int
    specs: dict[str, Any]
    is_low_stock: bool
    is_active: bool


class ComponentRead(ComponentShort):
    sku: str
    description: str | None


class ComponentSort(StrEnum):
    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    NAME = "name"


class ComponentFilters(PaginationParams):
    """Query-параметры каталога: GET /components?category=cpu&min_price=10000&sort=price_asc"""

    category: str | None = Field(default=None, description="slug категории")
    brand: str | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    search: str | None = Field(default=None, min_length=1, max_length=100)
    in_stock: bool = False
    sort: ComponentSort = ComponentSort.NEWEST


class ComponentAdminFilters(ComponentFilters):
    low_stock: bool = False
    is_active: bool | None = Field(default=None, description="None — показывать и активные, и скрытые")
