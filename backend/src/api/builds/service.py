from decimal import Decimal

from src.api.builds.exceptions import BuildNotFoundError
from src.api.builds.mappers import to_build_read, to_build_short
from src.api.builds.repository import AbstractBuildRepository
from src.api.builds.schemas import BuildRead, BuildShort
from src.schemas.base import Page, PaginationParams


class BuildService:
    """Каталог готовых сборок магазина."""

    def __init__(self, builds: AbstractBuildRepository, assembly_fee: Decimal) -> None:
        self._builds = builds
        self._assembly_fee = assembly_fee

    async def list_presets(self, pagination: PaginationParams) -> Page[BuildShort]:
        items, total = await self._builds.list_presets(pagination.limit, pagination.offset)
        return Page[BuildShort](
            items=[to_build_short(b, self._assembly_fee) for b in items],
            total=total,
            limit=pagination.limit,
            offset=pagination.offset,
        )

    async def get_preset(self, build_id: int) -> BuildRead:
        build = await self._builds.get_detailed(build_id)
        if build is None or not (build.is_preset and build.is_published):
            raise BuildNotFoundError
        return to_build_read(build, self._assembly_fee)
