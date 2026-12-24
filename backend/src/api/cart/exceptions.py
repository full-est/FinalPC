from src.exceptions import BusinessRuleError, NotFoundError


class CartItemNotFoundError(NotFoundError):
    code = "cart_item_not_found"
    message = "Позиция корзины не найдена"


class ProductUnavailableError(BusinessRuleError):
    code = "product_unavailable"
    message = "Товар недоступен для заказа"


class CartQuantityLimitError(BusinessRuleError):
    code = "cart_quantity_limit"
    message = "Превышено максимальное количество товара в позиции"
