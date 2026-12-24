from src.main import create_app


def test_query_models_are_flattened() -> None:
    """Pydantic-модель в Query() разворачивается в отдельные параметры, только если она —
    единственный query-параметр эндпоинта. Иначе в API появляется параметр `filters`
    или `pagination`, и запрос без него падает с 422."""
    spec = create_app().openapi()
    offenders = [
        f"{method.upper()} {path}: {param['name']}"
        for path, operations in spec["paths"].items()
        for method, operation in operations.items()
        for param in operation.get("parameters", [])
        if param["in"] == "query" and param["name"] in {"filters", "pagination"}
    ]
    assert offenders == []
