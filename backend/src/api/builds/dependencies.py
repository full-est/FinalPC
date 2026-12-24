from typing import Annotated

from fastapi import Depends

from src.api.builds.repository import AbstractBuildRepository, BuildRepository
from src.api.builds.service import BuildService
from src.core.database.connection import SessionDep


def get_build_repository(session: SessionDep) -> AbstractBuildRepository:
    return BuildRepository(session)


BuildRepositoryDep = Annotated[AbstractBuildRepository, Depends(get_build_repository)]


def get_build_service(builds: BuildRepositoryDep) -> BuildService:
    return BuildService(builds)


BuildServiceDep = Annotated[BuildService, Depends(get_build_service)]
