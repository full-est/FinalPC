from src.exceptions import ConflictError


class InvalidStatusTransitionError(ConflictError):
    code = "invalid_status_transition"
    message = "Недопустимая смена статуса заказа"
