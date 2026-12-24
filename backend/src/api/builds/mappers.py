"""Преобразование ORM-сборки в DTO. Требует загруженных items -> component (category, stock)."""

from src.api.builds.pricing import BuildPrice, calculate_build_price
from src.api.builds.schemas import BuildComponentRead, BuildRead
from src.api.catalog.schemas import ComponentShort
from src.core.models import Build


def build_price(build: Build) -> BuildPrice:
    return calculate_build_price(
        ((i.component.price, i.quantity) for i in build.items),
        sale_price=build.sale_price if build.is_preset else None,
    )


def is_build_available(build: Build, quantity: int = 1) -> bool:
    """Все комплектующие активны и есть на складе в нужном количестве."""
    return bool(build.items) and all(
        item.component.is_active and item.component.stock_quantity >= item.quantity * quantity
        for item in build.items
    )


def to_build_read(build: Build) -> BuildRead:
    return BuildRead(
        id=build.id,
        name=build.name,
        slug=build.slug,
        image_url=build.image_url,
        price=build_price(build).total_price,
        is_preset=build.is_preset,
        is_published=build.is_published,
        created_at=build.created_at,
        description=build.description,
        items=[
            BuildComponentRead(component=ComponentShort.model_validate(item.component), quantity=item.quantity)
            for item in build.items
        ],
        is_available=is_build_available(build),
    )
