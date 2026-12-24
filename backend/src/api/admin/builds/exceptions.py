from src.exceptions import AlreadyExistsError


class BuildSlugExistsError(AlreadyExistsError):
    code = "build_slug_exists"
    message = "Сборка с таким slug уже существует"
