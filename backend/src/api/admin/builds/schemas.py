from datetime import datetime

from pydantic import Field

from src.api.admin.catalog.schemas import Price
from src.api.builds.schemas import BuildRead
from src.api.configurator.schemas import ConfigurationItems, ConfigurationSave
from src.schemas.base import PaginationParams, PatchSchema
from src.schemas.fields import NameStr, SlugStr, UrlStr


class PresetBuildFilters(PaginationParams):
    is_published: bool | None = Field(default=None, description="None — и опубликованные, и черновики")


class PresetBuildCreate(ConfigurationSave):
    sale_price: Price | None = None
    slug: SlugStr | None = None
    image_url: UrlStr | None = None
    is_published: bool = False


class PresetBuildUpdate(PatchSchema):
    NON_NULLABLE = frozenset({"name", "is_published", "items"})

    name: NameStr | None = None
    sale_price: Price | None = None
    slug: SlugStr | None = None
    description: str | None = Field(default=None, max_length=2000)
    image_url: UrlStr | None = None
    is_published: bool | None = None
    items: ConfigurationItems | None = None


class AdminBuildRead(BuildRead):
    sale_price: Price | None
    updated_at: datetime
