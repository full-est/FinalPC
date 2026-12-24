from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any

from pydantic import Field, StringConstraints

from src.api.catalog.schemas import ComponentRead
from src.schemas.base import BaseSchema, PatchSchema
from src.schemas.fields import NameStr, SlugStr, UrlStr

Price = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
BrandStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
SkuStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]


# --- Категории ---


class CategoryCreate(BaseSchema):
    slug: SlugStr
    name: NameStr


class CategoryUpdate(PatchSchema):
    NON_NULLABLE = frozenset({"slug", "name"})

    slug: SlugStr | None = None
    name: NameStr | None = None


# --- Комплектующие ---


class ComponentCreate(BaseSchema):
    category_id: int
    name: NameStr
    brand: BrandStr
    sku: SkuStr
    price: Price
    description: str | None = None
    image_url: UrlStr | None = None
    specs: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True
    stock_quantity: int = Field(0, ge=0, description="Начальный остаток на складе")


class ComponentUpdate(PatchSchema):
    """Остаток здесь не меняется — для склада отдельные эндпоинты."""

    NON_NULLABLE = frozenset({"category_id", "name", "brand", "sku", "price", "specs", "is_active"})

    category_id: int | None = None
    name: NameStr | None = None
    brand: BrandStr | None = None
    sku: SkuStr | None = None
    price: Price | None = None
    description: str | None = None
    image_url: UrlStr | None = None
    specs: dict[str, Any] | None = None
    is_active: bool | None = None


class AdminComponentRead(ComponentRead):
    is_active: bool
    created_at: datetime
    updated_at: datetime


# --- Склад ---


class StockSet(BaseSchema):
    quantity: int = Field(ge=0)


class StockAdjust(BaseSchema):
    delta: int = Field(description="Положительное — приход, отрицательное — списание")


class StockRead(BaseSchema):
    component_id: int
    quantity: int
