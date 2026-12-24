from typing import Annotated

from fastapi import APIRouter, Query, status

from src.api.admin.builds.dependencies import AdminBuildServiceDep
from src.api.admin.builds.schemas import AdminBuildRead, PresetBuildCreate, PresetBuildFilters, PresetBuildUpdate
from src.schemas.base import Page

router = APIRouter(prefix="/builds", tags=["Admin: Builds"])


@router.get("", response_model=Page[AdminBuildRead])
async def list_builds(
    filters: Annotated[PresetBuildFilters, Query()], service: AdminBuildServiceDep
) -> Page[AdminBuildRead]:
    return await service.list_presets(filters)


@router.post("", response_model=AdminBuildRead, status_code=status.HTTP_201_CREATED)
async def create_build(data: PresetBuildCreate, service: AdminBuildServiceDep) -> AdminBuildRead:
    return await service.create_preset(data)


@router.get("/{build_id}", response_model=AdminBuildRead)
async def get_build(build_id: int, service: AdminBuildServiceDep) -> AdminBuildRead:
    return await service.get_preset(build_id)


@router.patch("/{build_id}", response_model=AdminBuildRead)
async def update_build(build_id: int, data: PresetBuildUpdate, service: AdminBuildServiceDep) -> AdminBuildRead:
    return await service.update_preset(build_id, data)


@router.delete("/{build_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_build(build_id: int, service: AdminBuildServiceDep) -> None:
    await service.delete_preset(build_id)
