from src.exceptions import NotFoundError


class BuildNotFoundError(NotFoundError):
    code = "build_not_found"
    message = "Сборка не найдена"
