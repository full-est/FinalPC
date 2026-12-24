from decimal import Decimal
from typing import Annotated

from fastapi import Depends

from src.api.builds.repository import AbstractBuildRepository, BuildRepository
from src.api.builds.service import BuildService
from src.config import get_settings
from src.core.database.connection import SessionDep


def get_assembly_fee() -> Decimal:
    return get_settings().BUILD_ASSEMBLY_FEE


AssemblyFeeDep = Annotated[Decimal, Depends(get_assembly_fee)]


def get_build_repository(session: SessionDep) -> AbstractBuildRepository:
    return BuildRepository(session)


BuildRepositoryDep = Annotated[AbstractBuildRepository, Depends(get_build_repository)]


def get_build_service(builds: BuildRepositoryDep, assembly_fee: AssemblyFeeDep) -> BuildService:
    return BuildService(builds, assembly_fee)


BuildServiceDep = Annotated[BuildService, Depends(get_build_service)]
