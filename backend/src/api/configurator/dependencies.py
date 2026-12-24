from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from src.api.builds.dependencies import BuildRepositoryDep
from src.api.catalog.dependencies import CategoryRepositoryDep, ComponentRepositoryDep
from src.api.configurator.compatibility import CompatibilityChecker
from src.api.configurator.service import ConfiguratorService
from src.core.database.unit_of_work import UnitOfWorkDep


@lru_cache
def get_compatibility_checker() -> CompatibilityChecker:
    return CompatibilityChecker()


def get_configurator_service(
    categories: CategoryRepositoryDep,
    components: ComponentRepositoryDep,
    builds: BuildRepositoryDep,
    uow: UnitOfWorkDep,
    checker: Annotated[CompatibilityChecker, Depends(get_compatibility_checker)],
) -> ConfiguratorService:
    return ConfiguratorService(components, builds, uow, checker, categories)


ConfiguratorServiceDep = Annotated[ConfiguratorService, Depends(get_configurator_service)]
