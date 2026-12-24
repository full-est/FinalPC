from typing import Annotated

from fastapi import APIRouter, Query

from src.api.builds.dependencies import BuildServiceDep
from src.api.builds.schemas import BuildFilters, BuildRead
from src.schemas.base import Page

router = APIRouter(prefix="/builds", tags=["Builds"])


@router.get("", response_model=Page[BuildRead])
async def list_builds(
    pagination: Annotated[BuildFilters, Query()],
    service: BuildServiceDep,
) -> Page[BuildRead]:
    return await service.list_presets(pagination)


@router.get("/{build_id}", response_model=BuildRead)
async def get_build(build_id: int, service: BuildServiceDep) -> BuildRead:
    return await service.get_preset(build_id)
