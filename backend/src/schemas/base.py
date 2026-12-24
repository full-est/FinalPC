from typing import Any, ClassVar, Generic, Self, TypeVar

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

ItemT = TypeVar("ItemT")


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PatchSchema(BaseSchema):
    """Схема частичного обновления: все поля необязательные, в сервис уходят только
    переданные (`model_dump(exclude_unset=True)`). Явный null запрещён для полей,
    перечисленных в NON_NULLABLE — иначе БД ответила бы ошибкой NOT NULL."""

    NON_NULLABLE: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def _forbid_explicit_nulls(self) -> Self:
        nulls = sorted(f for f in self.model_fields_set & self.NON_NULLABLE if getattr(self, f) is None)
        if nulls:
            raise ValueError(f"Поля не могут быть null: {', '.join(nulls)}")
        return self

    def changes(self) -> dict[str, Any]:
        return self.model_dump(exclude_unset=True)


class PaginationParams(BaseSchema):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    page: int | None = Field(default=None, ge=1)
    size: int | None = Field(default=None, ge=1, le=100)

    @model_validator(mode="after")
    def resolve_page(self) -> Self:
        # При указании страницы используем нумерацию с единицы.
        if self.page is not None or self.size is not None:
            self.limit = self.size or self.limit
            self.offset = ((self.page or 1) - 1) * self.limit
        return self


class Page(BaseSchema, Generic[ItemT]):
    items: list[ItemT]
    total: int
    limit: int
    offset: int

    @computed_field
    @property
    def page(self) -> int:
        return self.offset // self.limit + 1

    @computed_field
    @property
    def size(self) -> int:
        return self.limit

    @computed_field
    @property
    def pages(self) -> int:
        return (self.total + self.limit - 1) // self.limit


class MessageResponse(BaseSchema):
    message: str
