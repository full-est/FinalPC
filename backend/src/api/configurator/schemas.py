from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, Field

from src.api.builds.schemas import BuildComponentRead
from src.api.configurator.compatibility import IssueSeverity
from src.schemas.base import BaseSchema
from src.schemas.fields import NameStr


class ConfigurationItemIn(BaseSchema):
    component_id: int
    quantity: int = Field(1, ge=1, le=8)


def _ensure_unique_components(items: list[ConfigurationItemIn]) -> list[ConfigurationItemIn]:
    ids = [item.component_id for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("Комплектующие не должны повторяться — используйте quantity")
    return items


# Состав сборки. Переиспользуется в админке для готовых сборок.
ConfigurationItems = Annotated[
    list[ConfigurationItemIn],
    Field(min_length=1, max_length=30),
    AfterValidator(_ensure_unique_components),
]


class ConfigurationCheckRequest(BaseSchema):
    items: ConfigurationItems


class ConfigurationSave(ConfigurationCheckRequest):
    name: NameStr
    description: str | None = Field(None, max_length=2000)


class CompatibilityIssueRead(BaseSchema):
    category: str | None = None
    code: str
    message: str
    severity: IssueSeverity
    component_ids: list[int]


class ConfigurationCheckResult(BaseSchema):
    items: list[BuildComponentRead]
    issues: list[CompatibilityIssueRead]
    missing_categories: list[str]
    is_compatible: bool = Field(serialization_alias="compatible")
    is_complete: bool = Field(serialization_alias="complete")
    components_price: Decimal
    total_price: Decimal
    power_draw: int
