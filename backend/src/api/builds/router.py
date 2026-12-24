from typing import Annotated

from fastapi import APIRouter, Query

from src.api.builds.dependencies import BuildServiceDep
from src.api.builds.schemas import BuildRead, BuildShort
from src.schemas.base import Page, PaginationParams

router = APIRouter(prefix="/builds", tags=["Builds"])


@router.get("", response_model=Page[BuildShort])
async def list_builds(
    pagination: Annotated[PaginationParams, Query()],
    service: BuildServiceDep,
) -> Page[BuildShort]:
    return await service.list_presets(pagination)


@router.get("/{build_id}", response_model=BuildRead)
async def get_build(build_id: int, service: BuildServiceDep) -> BuildRead:
    return await service.get_preset(build_id)
