"""Преобразование ORM-сборки в DTO. Требует загруженных items -> component (category, stock)."""

from decimal import Decimal

from src.api.builds.pricing import calculate_build_price
from src.api.builds.schemas import BuildComponentRead, BuildPriceRead, BuildRead, BuildShort
from src.api.catalog.schemas import ComponentShort
from src.core.models import Build


def build_price(build: Build, assembly_fee: Decimal) -> BuildPriceRead:
    price = calculate_build_price(((i.component.price, i.quantity) for i in build.items), assembly_fee)
    return BuildPriceRead.model_validate(price)


def is_build_available(build: Build, quantity: int = 1) -> bool:
    """Все комплектующие активны и есть на складе в нужном количестве."""
    return bool(build.items) and all(
        item.component.is_active and item.component.stock_quantity >= item.quantity * quantity
        for item in build.items
    )


def to_build_short(build: Build, assembly_fee: Decimal) -> BuildShort:
    return BuildShort(
        id=build.id,
        name=build.name,
        slug=build.slug,
        image_url=build.image_url,
        price=build_price(build, assembly_fee),
        is_available=is_build_available(build),
    )


def to_build_read(build: Build, assembly_fee: Decimal) -> BuildRead:
    return BuildRead(
        **to_build_short(build, assembly_fee).model_dump(),
        description=build.description,
        components=[
            BuildComponentRead(component=ComponentShort.model_validate(item.component), quantity=item.quantity)
            for item in build.items
        ],
    )
