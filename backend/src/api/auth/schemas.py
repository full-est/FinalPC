from typing import Annotated

from pydantic import AfterValidator, EmailStr

from src.core.models import UserRole
from src.schemas.base import BaseSchema
from src.schemas.fields import NameStr, PasswordStr, PhoneStr

NormalizedEmail = Annotated[EmailStr, AfterValidator(str.lower)]


class RegisterRequest(BaseSchema):
    email: NormalizedEmail
    password: PasswordStr
    full_name: NameStr | None = None
    phone: PhoneStr | None = None


class LoginRequest(BaseSchema):
    email: NormalizedEmail
    password: str


class RefreshRequest(BaseSchema):
    refresh_token: str


class TokenPair(BaseSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthenticatedUser(BaseSchema):
    """Минимум данных о текущем пользователе, который нужен роутерам и сервисам."""

    id: int
    email: str
    role: UserRole

    @property
    def is_admin(self) -> bool:
        return self.role is UserRole.ADMIN
