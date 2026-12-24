from src.api.builds.mappers import to_build_read
from src.api.builds.pricing import calculate_build_price
from src.api.builds.repository import AbstractBuildRepository
from src.api.builds.schemas import BuildComponentRead, BuildRead
from src.api.catalog.exceptions import ComponentNotFoundError
from src.api.catalog.repository import AbstractCategoryRepository, AbstractComponentRepository
from src.api.catalog.schemas import ComponentShort
from src.api.configurator.compatibility import CompatibilityChecker, Part, power_draw
from src.api.configurator.exceptions import ConfigurationNotFoundError, InvalidConfigurationError
from src.api.configurator.schemas import (
    CompatibilityIssueRead,
    ConfigurationCheckRequest,
    ConfigurationCheckResult,
    ConfigurationSave,
)
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import Build


class ConfiguratorService:
    """Сборка ПК: проверка совместимости, расчёт цены, сохранённые конфигурации пользователя.

    Сохранённая конфигурация — это Build с is_preset=False и owner_id=пользователь.
    Сохранить можно только полную и совместимую конфигурацию, поэтому всё, что лежит
    в БД, можно сразу класть в корзину.
    """

    def __init__(
        self,
        components: AbstractComponentRepository,
        builds: AbstractBuildRepository,
        uow: AbstractUnitOfWork,
        checker: CompatibilityChecker,
        categories: AbstractCategoryRepository,
    ) -> None:
        self._components = components
        self._builds = builds
        self._uow = uow
        self._checker = checker
        self._categories = categories

    async def check(self, data: ConfigurationCheckRequest) -> ConfigurationCheckResult:
        quantities = {item.component_id: item.quantity for item in data.items}
        components = await self._components.get_many_detailed(quantities.keys())
        found = {c.id: c for c in components if c.is_active}
        if missing := sorted(quantities.keys() - found.keys()):
            raise ComponentNotFoundError(details={"component_ids": missing})

        categories = await self._categories.list_all()
        parts = [Part(c.id, c.name, c.category.slug, c.specs, quantities[c.id]) for c in found.values()]
        report = self._checker.check(
            parts,
            required=frozenset(c.slug for c in categories if c.is_required),
            limits={c.slug: c.max_quantity for c in categories},
        )
        price = calculate_build_price((c.price, quantities[c.id]) for c in found.values())
        return ConfigurationCheckResult(
            items=[
                BuildComponentRead(component=ComponentShort.model_validate(found[cid]), quantity=qty)
                for cid, qty in quantities.items()
            ],
            issues=[
                CompatibilityIssueRead(
                    code=issue.code, severity=issue.severity, message=issue.message,
                    component_ids=list(issue.component_ids),
                    category=found[issue.component_ids[0]].category.slug if issue.component_ids else None,
                )
                for issue in report.issues
            ],
            missing_categories=report.missing_categories,
            is_compatible=report.is_compatible,
            is_complete=report.is_complete,
            components_price=price.components_price,
            total_price=price.total_price,
            power_draw=power_draw(parts),
        )

    async def list_configurations(self, user_id: int) -> list[BuildRead]:
        return [to_build_read(b) for b in await self._builds.list_by_owner(user_id)]

    async def get_configuration(self, user_id: int, build_id: int) -> BuildRead:
        return to_build_read(await self._get_owned(user_id, build_id))

    async def create_configuration(self, user_id: int, data: ConfigurationSave) -> BuildRead:
        await self.ensure_valid(data)
        build = Build(name=data.name, description=data.description, is_preset=False, owner_id=user_id, items=[])
        await self._builds.add(build)
        await self._builds.replace_items(build, self._item_pairs(data))
        await self._uow.commit()
        return await self.get_configuration(user_id, build.id)

    async def update_configuration(self, user_id: int, build_id: int, data: ConfigurationSave) -> BuildRead:
        build = await self._get_owned(user_id, build_id)
        await self.ensure_valid(data)
        build.name = data.name
        build.description = data.description
        await self._builds.replace_items(build, self._item_pairs(data))
        await self._uow.commit()
        return await self.get_configuration(user_id, build_id)

    async def delete_configuration(self, user_id: int, build_id: int) -> None:
        build = await self._get_owned(user_id, build_id)
        await self._builds.delete(build)
        await self._uow.commit()

    async def ensure_valid(self, data: ConfigurationCheckRequest) -> None:
        """Бросает InvalidConfigurationError, если сборка неполная или несовместимая.
        Используется и для пользовательских конфигураций, и для готовых сборок в админке."""
        result = await self.check(data)
        if not (result.is_compatible and result.is_complete):
            raise InvalidConfigurationError(
                details={
                    "issues": [i.model_dump(mode="json") for i in result.issues],
                    "missing_categories": result.missing_categories,
                }
            )

    async def _get_owned(self, user_id: int, build_id: int) -> Build:
        build = await self._builds.get_detailed(build_id)
        # Чужие и готовые сборки отдаём как «не найдено», чтобы не раскрывать их существование.
        if build is None or build.is_preset or build.owner_id != user_id:
            raise ConfigurationNotFoundError
        return build

    @staticmethod
    def _item_pairs(data: ConfigurationCheckRequest) -> list[tuple[int, int]]:
        return [(item.component_id, item.quantity) for item in data.items]
