from datetime import datetime

from pydantic import EmailStr, Field

from src.core.models import UserRole
from src.schemas.base import BaseSchema
from src.schemas.fields import NameStr, PasswordStr, PhoneStr


class UserRead(BaseSchema):
    id: int
    email: EmailStr
    full_name: str | None
    phone: str | None
    role: UserRole
    created_at: datetime


class UserUpdate(BaseSchema):
    full_name: NameStr | None = None
    phone: PhoneStr | None = None


class PasswordChange(BaseSchema):
    current_password: str
    new_password: PasswordStr


class UserFilters(BaseSchema):
    search: str | None = Field(None, min_length=1, max_length=100, description="email или имя")
    role: UserRole | None = None
    is_active: bool | None = None
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)
