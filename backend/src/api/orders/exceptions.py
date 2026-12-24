from src.exceptions import BusinessRuleError, ConflictError, NotFoundError


class OrderNotFoundError(NotFoundError):
    code = "order_not_found"
    message = "Заказ не найден"


class EmptyCartError(BusinessRuleError):
    code = "empty_cart"
    message = "Корзина пуста"


class UnavailableItemsError(BusinessRuleError):
    code = "unavailable_items"
    message = "Некоторые товары в корзине больше не продаются"


class InsufficientStockError(ConflictError):
    code = "insufficient_stock"
    message = "Недостаточно товара на складе"


class OrderCannotBeCancelledError(ConflictError):
    code = "order_cannot_be_cancelled"
    message = "Заказ в текущем статусе нельзя отменить"
