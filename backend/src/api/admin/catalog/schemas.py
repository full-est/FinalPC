from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any

from pydantic import AfterValidator, Field, StringConstraints

from src.api.catalog.schemas import ComponentRead
from src.schemas.base import BaseSchema, PatchSchema
from src.schemas.fields import NameStr, SlugStr, UrlStr

Price = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
BrandStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
SkuStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]


# --- Категории ---


class CategoryCreate(BaseSchema):
    is_required: bool | None = None
    max_quantity: int | None = Field(default=None, ge=1, le=240)
    sort_order: int | None = None
    slug: SlugStr
    name: NameStr


class CategoryUpdate(PatchSchema):
    NON_NULLABLE = frozenset({"slug", "name", "is_required", "max_quantity", "sort_order"})

    is_required: bool | None = None
    max_quantity: int | None = Field(default=None, ge=1, le=240)
    sort_order: int | None = None

    slug: SlugStr | None = None
    name: NameStr | None = None


# --- Комплектующие ---


def validate_specs(specs: dict[str, Any]) -> dict[str, Any]:
    # Числовые ключи читаются правилами конфигуратора как целые значения.
    for key in ("tdp", "max_tdp", "modules", "ram_slots", "memory_slots", "length_mm", "max_gpu_length_mm", "wattage"):
        if key in specs:
            value = str(specs[key])
            if not value.isascii() or not value.isdigit() or len(value) > 9:
                raise ValueError(f"{key}: ожидается неотрицательное целое число")
            specs[key] = int(value)
    for key in ("sockets", "form_factors", "supported_form_factors"):
        if key in specs:
            values = specs[key]
            if isinstance(values, str):
                values = [part.strip() for part in values.split(",")]
            if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
                raise ValueError(f"{key}: ожидается список строк")
            specs[key] = values
    return specs


Specs = Annotated[dict[str, Any], AfterValidator(validate_specs)]


class ComponentCreate(BaseSchema):
    category_id: int
    name: NameStr
    brand: BrandStr
    sku: SkuStr
    cost_price: Price | None = None
    price: Price
    description: str | None = None
    image_url: UrlStr | None = None
    specs: Specs = Field(default_factory=dict)
    is_active: bool = True
    low_stock_threshold: int = Field(default=5, ge=0)
    stock_quantity: int = Field(default=0, ge=0, description="Начальный остаток на складе")


class ComponentUpdate(PatchSchema):
    """Остаток здесь не меняется — для склада отдельные эндпоинты."""

    low_stock_threshold: int | None = Field(default=None, ge=0)
    NON_NULLABLE = frozenset({"low_stock_threshold", "category_id", "name", "brand", "sku", "price", "specs", "is_active"})

    category_id: int | None = None
    name: NameStr | None = None
    brand: BrandStr | None = None
    sku: SkuStr | None = None
    cost_price: Price | None = None
    price: Price | None = None
    description: str | None = None
    image_url: UrlStr | None = None
    specs: Specs | None = None
    is_active: bool | None = None


class AdminComponentRead(ComponentRead):
    cost_price: Decimal | None
    low_stock_threshold: int
    created_at: datetime
    updated_at: datetime


# --- Склад ---


class StockSet(BaseSchema):
    quantity: int = Field(ge=0)


class StockAdjust(BaseSchema):
    delta: int = Field(description="Положительное — приход, отрицательное — списание")


class StockRead(BaseSchema):
    low_stock_threshold: int
    component_id: int
    quantity: int
