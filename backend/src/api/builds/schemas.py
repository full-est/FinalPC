from decimal import Decimal

from src.api.catalog.schemas import ComponentShort
from src.schemas.base import BaseSchema


class BuildPriceRead(BaseSchema):
    components_price: Decimal
    assembly_fee: Decimal
    total_price: Decimal


class BuildComponentRead(BaseSchema):
    component: ComponentShort
    quantity: int


class BuildShort(BaseSchema):
    id: int
    name: str
    slug: str | None
    image_url: str | None
    price: BuildPriceRead
    is_available: bool


class BuildRead(BuildShort):
    description: str | None
    components: list[BuildComponentRead]
