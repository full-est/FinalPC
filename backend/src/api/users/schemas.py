from datetime import datetime

from pydantic import EmailStr, Field

from src.core.models import UserRole
from src.schemas.base import BaseSchema, PaginationParams
from src.schemas.fields import NameStr, PasswordStr, PhoneStr


class UserRead(BaseSchema):
    id: int
    email: EmailStr
    full_name: str | None
    phone: str | None
    role: UserRole
    is_active: bool
    created_at: datetime


class UserUpdate(BaseSchema):
    full_name: NameStr | None = None
    phone: PhoneStr | None = None


class PasswordChange(BaseSchema):
    current_password: str
    new_password: PasswordStr


class UserFilters(PaginationParams):
    search: str | None = Field(None, min_length=1, max_length=100, description="email или имя")
    role: UserRole | None = None
    is_active: bool | None = None
