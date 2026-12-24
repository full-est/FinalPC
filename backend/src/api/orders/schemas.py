from datetime import datetime
from decimal import Decimal

from pydantic import Field, computed_field

from src.core.models import OrderStatus
from src.schemas.base import BaseSchema, PaginationParams
from src.schemas.fields import NameStr, PhoneStr


class OrderCreate(BaseSchema):
    contact_name: NameStr
    contact_phone: PhoneStr
    delivery_address: str = Field(min_length=5, max_length=1000)
    comment: str | None = Field(None, max_length=2000)


class OrderFilters(PaginationParams):
    search: str | None = Field(None, max_length=100)
    status: OrderStatus | None = None
    user_id: int | None = None
    created_from: datetime | None = None
    created_to: datetime | None = None


class OrderCompositionItem(BaseSchema):
    component_id: int
    name: str
    unit_price: Decimal
    quantity: int


class OrderItemRead(BaseSchema):
    id: int
    component_id: int | None
    build_id: int | None
    title: str
    unit_price: Decimal
    quantity: int
    composition: list[OrderCompositionItem] | None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


class OrderStatusEventRead(BaseSchema):
    """Шаг истории для покупателя: только хронология, без автора и внутренних комментариев."""

    id: int
    from_status: OrderStatus | None
    to_status: OrderStatus
    created_at: datetime


class OrderRead(BaseSchema):
    user_id: int
    id: int
    status: OrderStatus
    total_price: Decimal
    contact_name: str
    contact_phone: str
    delivery_address: str
    comment: str | None
    admin_comment: str | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead]
    status_history: list[OrderStatusEventRead]
