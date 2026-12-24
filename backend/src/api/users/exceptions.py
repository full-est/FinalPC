from src.exceptions import AlreadyExistsError, BusinessRuleError, NotFoundError


class UserNotFoundError(NotFoundError):
    code = "user_not_found"
    message = "Пользователь не найден"


class UserAlreadyExistsError(AlreadyExistsError):
    code = "user_already_exists"
    message = "Пользователь с таким email уже зарегистрирован"


class WrongPasswordError(BusinessRuleError):
    code = "wrong_password"
    message = "Текущий пароль указан неверно"
