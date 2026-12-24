from src.exceptions import BusinessRuleError


class CannotModifySelfError(BusinessRuleError):
    code = "cannot_modify_self"
    message = "Нельзя снять с себя права администратора или заблокировать себя"
