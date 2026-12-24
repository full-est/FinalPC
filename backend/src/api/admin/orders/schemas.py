from pydantic import Field, computed_field

from src.api.orders.schemas import OrderRead, OrderStatusEventRead
from src.api.orders.status import ORDER_STATUS_TRANSITIONS
from src.core.models import OrderStatus, UserRole
from src.schemas.base import BaseSchema, PatchSchema


class StatusChangedBy(BaseSchema):
    id: int
    email: str
    role: UserRole


class AdminOrderStatusEventRead(OrderStatusEventRead):
    id: int
    comment: str | None
    changed_by: StatusChangedBy | None


class AdminOrderRead(OrderRead):
    user_id: int
    status_history: list[AdminOrderStatusEventRead]  # type: ignore[assignment]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def allowed_statuses(self) -> list[OrderStatus]:
        return sorted(ORDER_STATUS_TRANSITIONS[self.status])


class OrderStatusUpdate(BaseSchema):
    status: OrderStatus
    comment: str | None = Field(None, max_length=2000, description="Попадёт в историю, например причина отмены")


class AdminOrderUpdate(PatchSchema):
    admin_comment: str | None = Field(None, max_length=2000, description="Виден покупателю; null — очистить")
