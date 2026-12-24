from decimal import Decimal

from src.api.admin.builds.exceptions import BuildSlugExistsError
from src.api.admin.builds.schemas import AdminBuildRead, PresetBuildCreate, PresetBuildFilters, PresetBuildUpdate
from src.api.builds.exceptions import BuildNotFoundError
from src.api.builds.mappers import to_build_read
from src.api.builds.repository import AbstractBuildRepository
from src.api.configurator.schemas import ConfigurationCheckRequest, ConfigurationItemIn
from src.api.configurator.service import ConfiguratorService
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import Build
from src.schemas.base import Page


class AdminBuildService:
    """Управление готовыми сборками магазина. Состав проверяется теми же правилами
    совместимости, что и в пользовательском конфигураторе."""

    def __init__(
        self,
        builds: AbstractBuildRepository,
        configurator: ConfiguratorService,
        uow: AbstractUnitOfWork,
        assembly_fee: Decimal,
    ) -> None:
        self._builds = builds
        self._configurator = configurator
        self._uow = uow
        self._assembly_fee = assembly_fee

    async def list_presets(self, filters: PresetBuildFilters) -> Page[AdminBuildRead]:
        items, total = await self._builds.list_presets(
            filters.limit, filters.offset, is_published=filters.is_published
        )
        return Page[AdminBuildRead](
            items=[self._to_read(b) for b in items],
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    async def get_preset(self, build_id: int) -> AdminBuildRead:
        return self._to_read(await self._get_preset(build_id))

    async def create_preset(self, data: PresetBuildCreate) -> AdminBuildRead:
        if data.slug is not None:
            await self._ensure_slug_free(data.slug)
        await self._configurator.ensure_valid(data)

        build = Build(
            name=data.name,
            slug=data.slug,
            description=data.description,
            image_url=data.image_url,
            is_preset=True,
            is_published=data.is_published,
            items=[],
        )
        await self._builds.add(build)
        await self._builds.replace_items(build, self._item_pairs(data.items))
        await self._uow.commit()
        return await self.get_preset(build.id)

    async def update_preset(self, build_id: int, data: PresetBuildUpdate) -> AdminBuildRead:
        build = await self._get_preset(build_id)
        changes = data.changes()
        items = changes.pop("items", None)

        if changes.get("slug") is not None and changes["slug"] != build.slug:
            await self._ensure_slug_free(changes["slug"])
        if items is not None:
            assert data.items is not None
            await self._configurator.ensure_valid(ConfigurationCheckRequest(items=data.items))
            await self._builds.replace_items(build, self._item_pairs(data.items))

        for field, value in changes.items():
            setattr(build, field, value)
        await self._uow.commit()
        return await self.get_preset(build_id)

    async def delete_preset(self, build_id: int) -> None:
        build = await self._get_preset(build_id)
        # Позиции корзин удалятся каскадно, в заказах останется снимок (build_id → NULL).
        await self._builds.delete(build)
        await self._uow.commit()

    async def _get_preset(self, build_id: int) -> Build:
        build = await self._builds.get_detailed(build_id)
        if build is None or not build.is_preset:
            raise BuildNotFoundError
        return build

    async def _ensure_slug_free(self, slug: str) -> None:
        if await self._builds.get_by_slug(slug) is not None:
            raise BuildSlugExistsError

    def _to_read(self, build: Build) -> AdminBuildRead:
        return AdminBuildRead(
            **to_build_read(build, self._assembly_fee).model_dump(),
            is_published=build.is_published,
            created_at=build.created_at,
            updated_at=build.updated_at,
        )

    @staticmethod
    def _item_pairs(items: list[ConfigurationItemIn]) -> list[tuple[int, int]]:
        return [(item.component_id, item.quantity) for item in items]
