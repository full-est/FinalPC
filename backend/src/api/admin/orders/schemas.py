from decimal import Decimal

from pydantic import Field, computed_field

from src.api.orders.schemas import OrderItemRead, OrderRead, OrderStatusEventRead
from src.api.orders.status import ORDER_STATUS_TRANSITIONS
from src.core.models import OrderStatus, UserRole
from src.schemas.base import BaseSchema, PatchSchema


class OrderSummary(BaseSchema):
    total: int
    new: int
    in_progress: int
    revenue: Decimal


class StatusChangedBy(BaseSchema):
    id: int
    email: str
    role: UserRole


class AdminOrderStatusEventRead(OrderStatusEventRead):
    comment: str | None
    changed_by: StatusChangedBy | None
    changed_by_id: int | None = None


class AdminOrderItemRead(OrderItemRead):
    unit_cost: Decimal | None


class AdminOrderRead(OrderRead):
    items: list[AdminOrderItemRead]  # type: ignore[assignment]
    status_history: list[AdminOrderStatusEventRead]  # type: ignore[assignment]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def allowed_statuses(self) -> list[OrderStatus]:
        return sorted(ORDER_STATUS_TRANSITIONS[self.status])


class OrderStatusUpdate(BaseSchema):
    status: OrderStatus
    comment: str | None = Field(default=None, max_length=2000, description="Попадёт в историю, например причина отмены")


class AdminOrderUpdate(PatchSchema):
    admin_comment: str | None = Field(default=None, max_length=2000, description="Виден покупателю; null — очистить")
