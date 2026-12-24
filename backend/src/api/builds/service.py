from src.api.builds.exceptions import BuildNotFoundError
from src.api.builds.mappers import to_build_read
from src.api.builds.repository import AbstractBuildRepository
from src.api.builds.schemas import BuildFilters, BuildRead
from src.schemas.base import Page


class BuildService:
    """Каталог готовых сборок магазина."""

    def __init__(self, builds: AbstractBuildRepository) -> None:
        self._builds = builds

    async def list_presets(self, pagination: BuildFilters) -> Page[BuildRead]:
        items, total = await self._builds.list_presets(pagination.limit, pagination.offset, sort=pagination.sort)
        return Page[BuildRead](
            items=[to_build_read(b) for b in items],
            total=total,
            limit=pagination.limit,
            offset=pagination.offset,
        )

    async def get_preset(self, build_id: int) -> BuildRead:
        build = await self._builds.get_detailed(build_id)
        if build is None or not (build.is_preset and build.is_published):
            raise BuildNotFoundError
        return to_build_read(build)
