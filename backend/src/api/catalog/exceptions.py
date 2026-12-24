from src.exceptions import NotFoundError


class CategoryNotFoundError(NotFoundError):
    code = "category_not_found"
    message = "Категория не найдена"


class ComponentNotFoundError(NotFoundError):
    code = "component_not_found"
    message = "Комплектующая не найдена"
