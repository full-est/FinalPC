from datetime import datetime

from src.api.users.schemas import UserRead
from src.core.models import UserRole
from src.schemas.base import PatchSchema


class AdminUserRead(UserRead):
    is_active: bool
    updated_at: datetime


class AdminUserUpdate(PatchSchema):
    NON_NULLABLE = frozenset({"role", "is_active"})

    role: UserRole | None = None
    is_active: bool | None = None
