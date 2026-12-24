from decimal import Decimal

from pydantic import Field, model_validator

from src.api.builds.schemas import BuildShort
from src.api.catalog.schemas import ComponentShort
from src.schemas.base import BaseSchema

MAX_ITEM_QUANTITY = 99


class CartItemCreate(BaseSchema):
    component_id: int | None = None
    build_id: int | None = None
    quantity: int = Field(1, ge=1, le=MAX_ITEM_QUANTITY)

    @model_validator(mode="after")
    def _exactly_one_product(self) -> "CartItemCreate":
        if (self.component_id is None) == (self.build_id is None):
            raise ValueError("Укажите ровно одно из полей: component_id или build_id")
        return self


class CartItemUpdate(BaseSchema):
    quantity: int = Field(ge=1, le=MAX_ITEM_QUANTITY)


class CartItemRead(BaseSchema):
    id: int
    component: ComponentShort | None
    build: BuildShort | None
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    is_available: bool


class CartRead(BaseSchema):
    items: list[CartItemRead]
    total_quantity: int
    total_price: Decimal
