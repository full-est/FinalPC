from datetime import datetime
from decimal import Decimal
from typing import Literal

from src.api.catalog.schemas import ComponentShort
from src.schemas.base import BaseSchema, PaginationParams


class BuildFilters(PaginationParams):
    sort: Literal["price_asc", "price_desc"] | None = None


class BuildComponentRead(BaseSchema):
    component: ComponentShort
    quantity: int


class BuildRead(BaseSchema):
    id: int
    name: str
    slug: str | None
    image_url: str | None
    price: Decimal
    is_preset: bool
    is_published: bool
    created_at: datetime
    description: str | None
    items: list[BuildComponentRead]
    is_available: bool
