from typing import Annotated

from fastapi import Depends

from src.api.admin.builds.service import AdminBuildService
from src.api.builds.dependencies import AssemblyFeeDep, BuildRepositoryDep
from src.api.configurator.dependencies import ConfiguratorServiceDep
from src.core.database.unit_of_work import UnitOfWorkDep


def get_admin_build_service(
    builds: BuildRepositoryDep,
    configurator: ConfiguratorServiceDep,
    uow: UnitOfWorkDep,
    assembly_fee: AssemblyFeeDep,
) -> AdminBuildService:
    return AdminBuildService(builds, configurator, uow, assembly_fee)


AdminBuildServiceDep = Annotated[AdminBuildService, Depends(get_admin_build_service)]
