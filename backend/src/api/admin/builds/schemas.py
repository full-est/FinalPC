from datetime import datetime

from pydantic import Field

from src.api.builds.schemas import BuildRead
from src.api.configurator.schemas import ConfigurationItems, ConfigurationSave
from src.schemas.base import PaginationParams, PatchSchema
from src.schemas.fields import NameStr, SlugStr, UrlStr


class PresetBuildFilters(PaginationParams):
    is_published: bool | None = Field(None, description="None — и опубликованные, и черновики")


class PresetBuildCreate(ConfigurationSave):
    slug: SlugStr | None = None
    image_url: UrlStr | None = None
    is_published: bool = False


class PresetBuildUpdate(PatchSchema):
    NON_NULLABLE = frozenset({"name", "is_published", "items"})

    name: NameStr | None = None
    slug: SlugStr | None = None
    description: str | None = Field(None, max_length=2000)
    image_url: UrlStr | None = None
    is_published: bool | None = None
    items: ConfigurationItems | None = None


class AdminBuildRead(BuildRead):
    is_published: bool
    created_at: datetime
    updated_at: datetime
