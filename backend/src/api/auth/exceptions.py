from src.exceptions import AuthenticationError, PermissionDeniedError


class InvalidCredentialsError(AuthenticationError):
    code = "invalid_credentials"
    message = "Неверный email или пароль"


class InvalidTokenError(AuthenticationError):
    code = "invalid_token"
    message = "Токен недействителен или истёк"


class InactiveUserError(PermissionDeniedError):
    code = "inactive_user"
    message = "Учётная запись заблокирована"


class AdminRequiredError(PermissionDeniedError):
    code = "admin_required"
    message = "Действие доступно только администратору"
